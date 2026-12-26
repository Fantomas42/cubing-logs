"""
Build the site: Markdown articles in, static pages out.

An article describes its cubes in ``cube`` blocks. Each one becomes a still
image, drawn on a machine with a GPU and kept in ``stills/``, and a player,
a page of its own which ``cube.js`` opens in place of the image.
"""
import argparse
import hashlib
import io
import json
import re
import shutil
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from functools import partial
from http.server import SimpleHTTPRequestHandler
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

from cubing_algs import VCube
from cubing_algs import masks
from cubing_algs.display.options import OPTIONS
from cubing_algs.display.options import PageOptions
from cubing_algs.display.options import PictureOptions
from cubing_algs.display.options import option_names
from cubing_algs.display.options import resolve_option
from cubing_algs.display.options import unknown_name
from cubing_algs.display.palettes import register_palette
from cubing_algs.parsing import parse_moves
from cubing_algs.transform.invert import invert_moves
from jinja2 import Environment
from jinja2 import FileSystemLoader
from jinja2 import StrictUndefined
from markdown import Markdown

ROOT = Path(__file__).parent
ARTICLES = ROOT / 'articles'
STILLS = ROOT / 'stills'
PUBLIC = ROOT / 'public'

# Where GitHub Pages serves the site from.
BASE = '/cubing-logs/'

# The look of every cube of the site: a block may say otherwise.
LOOK = {'orientation': 'DF', 'palette': 'acid', 'material': 'stickers'}
STILL_LOOK = {'image_size': 900}
PLAYER_LOOK = {'speed': 0.6, 'loop': 1, 'image_size': 900, 'hold_end': 0}

register_palette('acid', {
    'faces': (
        '#FFFFFF', '#FF1F3D', '#00D65B', '#FFE500', '#FF7A00', '#2B2BFF',
    ),
    'cube_color': '#0A0A0A',
    'masked_background': '#50554B',
})

STILL_OPTIONS = option_names(PictureOptions)
PLAYER_OPTIONS = option_names(PageOptions)
BLOCK_KEYS = ('setup', 'moves', 'caption', *PLAYER_OPTIONS)

# What the templates say, by language.
TEXTS = {
    'fr': {
        'site': 'Cubing logs',
        'tagline': "Le Rubik's Cube expliqué, cubes à l'appui",
        'home': 'Tous les articles',
        'play': 'Animer',
        'turn': 'Manipuler',
        'close': 'Fermer',
        'pause': 'Pause',
        'contents': 'Étapes',
        'player': 'Lecteur',
        'back': 'Coup précédent',
        'on': 'Coup suivant',
        'again': 'Revenir au début',
        'slow': 'Lent',
        'front': 'Recadrer',
        'time': 'Avancement',
        'free': 'Fais glisser le cube pour le tourner.',
        'done': 'Terminé',
        'move': 'coup',
        'moves': 'coups',
    },
}

# A move in words: what turns, then how.
TURNED = {
    'fr': {
        'U': 'le dessus', 'D': 'le dessous', 'F': 'le devant',
        'B': "l'arrière", 'R': 'la droite', 'L': 'la gauche',
        'M': 'la tranche du milieu, comme L',
        'E': 'la tranche du milieu, comme D',
        'S': 'la tranche du milieu, comme F',
        'x': 'tout le cube, comme R', 'y': 'tout le cube, comme U',
        'z': 'tout le cube, comme F',
        'wide': 'sur deux couches',
    },
}
WAYS = {
    'fr': {
        '': 'un quart de tour', "'": 'un quart, sens inverse',
        '2': 'un demi-tour',
    },
}

# The paragraphs with a look of their own, by the words they open with.
PARTS = {
    'fr': {'Le but.': 'goal', "L'erreur classique.": 'trap'},
}
DEFAULT_LANGUAGE = 'fr'

BLOCK = re.compile(
    r'^```cube[ \t]*\n(.*?)^```[ \t]*$', re.MULTILINE | re.DOTALL,
)
UNREAD_BLOCK = re.compile(r'^\s*(?:```|~~~)\s*cube\b', re.MULTILINE)
HEADER = re.compile(r'\A---\n(.*?)^---\n', re.MULTILINE | re.DOTALL)
CUBE_ROOM = re.compile(r'(?:<div data-cube="\d+"></div>\s*)+')
RAW_MASK = re.compile(r'[0-4]{54}')
MOVE = re.compile(r"([UDFBRL])(w?)('|2|)|([udfbrl]|[MESxyz])('|2|)")
CHAPTER = re.compile(r'<h2 id="([^"]+)">(?:(\d+)\. )?(.*?)</h2>')
CONTENTS = re.compile(r'<div class="toc">.*?</div>\s*', re.DOTALL)


class ArticleError(Exception):
    """What stops the build, saying where in which article."""


@dataclass(frozen=True, slots=True)
class Cube:
    """
    A cube of an article.

    ``setup`` leads from the solved cube, held as ``orientation`` says, to
    the one the reader is shown first, and ``moves`` is what it plays.
    ``options`` are the ones of the rendering, the common look included.
    """

    setup: str
    moves: str
    caption: str
    options: dict[str, Any]

    @property
    def start(self) -> VCube:
        """The cube before its moves."""
        cube = VCube().oriented_copy(self.options['orientation'], full=True)
        cube.rotate(self.setup)

        return cube

    def look(self, names: list[str], base: dict[str, Any]) -> dict[str, Any]:
        """
        Gather the options one output takes.

        Args:
            names: The options it knows.
            base: Its own look, which the block has the last word over.

        Returns:
            The options. The orientation is left out: the cube is held
            already, and would be turned back.

        """
        return {
            name: value
            for name, value in {**base, **self.options}.items()
            if name in names and name != 'orientation'
        }

    @property
    def still(self) -> str:
        """
        The name of the image, which changes with what is drawn.

        The version of the library is not a part of it: ``--redraw`` is
        there for a rendering that evolves.
        """
        drawn = json.dumps([
            self.start.state, self.start.history,
            self.look(STILL_OPTIONS, STILL_LOOK),
        ], sort_keys=True)

        return f'{ hashlib.sha256(drawn.encode()).hexdigest()[:16] }.webp'

    def draw(self) -> bytes:
        """
        Draw the image, which takes a GPU.

        Returns:
            The bytes of a WebP.

        """
        # Only drawing needs it
        from PIL import Image  # ruff: ignore[import-outside-top-level]

        picture = self.start.render(**self.look(STILL_OPTIONS, STILL_LOOK))
        written = io.BytesIO()
        Image.open(io.BytesIO(picture)).save(written, 'WEBP', quality=88)

        return written.getvalue()

    def player(self) -> str:
        """
        Write the page playing the cube.

        Returns:
            Its HTML, which needs no other file.

        """
        options = self.look(PLAYER_OPTIONS, PLAYER_LOOK)
        options.setdefault('title', self.caption)

        return self.start.to_html(None, self.moves, **options).html


# The cube opening every page, which no article holds.
HERO = Cube(
    "R U2 F' L2 D B' R2 U F D2 L' B2", '', 'Un cube mélangé', dict(LOOK),
)


@dataclass(frozen=True, slots=True)
class Chapter:
    """A part of an article, under a heading of the second level."""

    anchor: str
    number: str
    title: str
    body: str


@dataclass(frozen=True, slots=True)
class Article:
    """An article, its cubes taken out of its text."""

    language: str
    slug: str
    title: str
    description: str
    date: str
    text: str
    cubes: tuple[Cube, ...]

    @property
    def url(self) -> str:
        """The address of the article."""
        return f'{ BASE }{ self.language }/{ self.slug }/'


def read_pairs(text: str, path: Path, line: int) -> dict[str, tuple[str, int]]:
    """
    Read ``key: value`` lines.

    Args:
        text: The lines.
        path: The article they come from.
        line: The number of the first one.

    Returns:
        Each value, and the line it is on.

    Raises:
        ArticleError: On a line that is no pair, or a key given twice.

    """
    pairs: dict[str, tuple[str, int]] = {}

    for number, content in enumerate(text.splitlines(), line):
        if not content.strip():
            continue

        key, colon, value = content.partition(':')
        key = key.strip()

        if not colon:
            msg = f'{ path }:{ number }: expected "key: value"'
            raise ArticleError(msg)

        if key in pairs:
            msg = f'{ path }:{ number }: "{ key }" is given twice'
            raise ArticleError(msg)

        pairs[key] = (value.strip(), number)

    return pairs


def read_mask(text: str) -> str:
    """
    Read a mask: names of ``cubing_algs.masks`` joined by ``|``, or codes.

    It is written from where the reader stands, as the solved cube is held,
    and follows its stickers from there. What a name leaves out is painted
    in the one color of the masked stickers; codes are taken as they are.

    Args:
        text: The mask, as the block writes it.

    Returns:
        One code per facelet.

    Raises:
        ValueError: When there is no such mask.

    """
    if RAW_MASK.fullmatch(text):
        return text

    known = [name for name in dir(masks) if name.endswith('_MASK')]
    names = [name.strip() for name in text.split('|')]

    for name in names:
        if name not in known:
            raise ValueError(unknown_name('mask', name, known))

    mask = masks.union_masks(*(getattr(masks, name) for name in names))

    return mask.replace('0', '2')


def turn_mask(mask: str, orientation: str) -> str:
    """
    Turn a mask from the hands of the reader to the ones of the library.

    The library follows a mask from the solved cube held in ``UF``, through
    every move and every rotation of the history.

    Args:
        mask: The mask, seen on the solved cube held in ``orientation``.
        orientation: The top and front faces of the cube.

    Returns:
        The same facelets, on the cube held in ``UF``.

    """
    held = VCube().oriented_copy(orientation)
    turned = VCube(mask, check=False)
    turned.rotate(held.compute_orientation_moves('UF'))

    return turned.state


def tell_move(move: str, language: str) -> str:
    """
    Say a move in words.

    Args:
        move: The move, in the notation of the articles.
        language: The language of the words.

    Returns:
        What turns, and how.

    Raises:
        ValueError: When there are no words for it.

    """
    found = MOVE.fullmatch(move)

    if not found:
        msg = f'no words for the move "{ move }"'
        raise ValueError(msg)

    face, wide, way, other, other_way = found.groups()
    turned = TURNED[language]
    name = face or other
    told = [turned[name if name in turned else name.upper()]]

    if wide or name not in turned:
        told.append(turned['wide'])

    return ', '.join([*told, WAYS[language][way or other_way or '']])


def read_value(key: str, text: str) -> Any:  # ruff: ignore[any-type]
    """
    Read a value of a ``cube`` block.

    Args:
        key: What it is the value of.
        text: The value, as the block writes it.

    Returns:
        The value, as the library takes it.

    Raises:
        ValueError: When there is no such key, or no words for a move.

    """
    if key not in BLOCK_KEYS:
        raise ValueError(unknown_name('key', key, BLOCK_KEYS))

    if key == 'caption':
        return text

    if key in {'setup', 'moves'}:
        # Trusted, a move that does not exist would be left there
        moves = str(parse_moves(text, trust_input=False))

        if key == 'moves':
            for move in moves.split():
                tell_move(move, DEFAULT_LANGUAGE)

        return moves

    if key == 'mask':
        return read_mask(text)

    if key == 'orientation':
        VCube().compute_orientation_moves(text)

    value = OPTIONS[key].read(text)
    resolve_option(key, value)

    return value


def read_cube(text: str, path: Path, line: int) -> Cube:
    """
    Read a ``cube`` block.

    Args:
        text: What is between its fences.
        path: The article it is in.
        line: The number of its first line.

    Returns:
        The cube.

    Raises:
        ArticleError: When something in it means nothing.

    """
    said: dict[str, Any] = {'moves': '', 'caption': ''}

    for key, (value, number) in read_pairs(text, path, line).items():
        try:
            said[key] = read_value(key, value)
        # Every flaw has its own error in the library, argparse's included
        except Exception as error:
            msg = f'{ path }:{ number }: { error }'
            raise ArticleError(msg) from error

    if not said['caption']:
        msg = f'{ path }:{ line }: a cube needs a caption'
        raise ArticleError(msg)

    options = LOOK | {
        key: value for key, value in said.items() if key in PLAYER_OPTIONS
    }

    if 'mask' in options:
        options['mask'] = turn_mask(options['mask'], options['orientation'])

    # Without a setup, the moves are the ones solving the cube
    undone = str(parse_moves(said['moves']).transform(invert_moves))

    return Cube(
        said.get('setup', undone), said['moves'], said['caption'], options,
    )


def read_article(path: Path) -> Article:
    """
    Read an article.

    Args:
        path: The Markdown file, in a folder named after its language.

    Returns:
        The article.

    Raises:
        ArticleError: When its header or one of its cubes cannot be read.

    """
    source = path.read_text(encoding='utf-8')
    header = HEADER.match(source)
    pairs = read_pairs(header[1], path, 2) if header else {}

    if set(pairs) != {'title', 'description', 'date'}:
        msg = f'{ path }:1: the header holds a title, a description and a date'
        raise ArticleError(msg)

    cubes: list[Cube] = []

    def take(block: re.Match[str]) -> str:
        """
        Take a cube out of the text.

        Returns:
            What holds its place.

        """
        line = source.count('\n', 0, block.start(1)) + 1
        cubes.append(read_cube(block[1], path, line))

        return f'\n<div data-cube="{ len(cubes) }"></div>\n'

    text = BLOCK.sub(take, source)

    # A fence left open, or indented, would be printed as it is
    if unread := UNREAD_BLOCK.search(text):
        msg = f'{ path }: a cube block cannot be read: { unread[0].strip() }'
        raise ArticleError(msg)

    return Article(
        path.parent.name, path.stem,
        **{key: value for key, (value, _line) in pairs.items()},
        text=HEADER.sub('', text), cubes=tuple(cubes),
    )


def read_articles(folder: Path = ARTICLES) -> list[Article]:
    """
    Read every article.

    Args:
        folder: Where they are, in a folder per language.

    Returns:
        The articles, the latest first.

    """
    return sorted(
        map(read_article, sorted(folder.glob('*/*.md'))),
        key=lambda article: article.date, reverse=True,
    )


def templates() -> Environment:
    """
    Open the templates.

    Returns:
        The environment they are rendered in.

    """
    environment = Environment(
        loader=FileSystemLoader(ROOT / 'templates'),
        autoescape=True, undefined=StrictUndefined,
        trim_blocks=True, lstrip_blocks=True,
    )
    environment.globals |= {'base': BASE, 'hero': HERO.still}
    environment.filters['tell_move'] = tell_move

    return environment


def render_text(article: Article, pages: Environment) -> str:
    """
    Turn the text of an article into HTML, its cubes put back.

    Args:
        article: The article.
        pages: The templates.

    Returns:
        The HTML of its body.

    """
    template = pages.get_template('cube.html')

    def put(room: re.Match[str]) -> str:
        """
        Put cubes following one another back, in one row.

        Returns:
            Their HTML.

        """
        return template.render(
            article=article, text=TEXTS[article.language],
            cubes=[
                (int(number), article.cubes[int(number) - 1])
                for number in re.findall(r'\d+', room[0])
            ],
        )

    markdown = Markdown(extensions=['tables', 'toc'])

    return CUBE_ROOM.sub(put, markdown.convert(article.text))


def read_chapters(body: str, language: str) -> tuple[str, list[Chapter]]:
    """
    Cut the body of an article into its chapters.

    The table of contents is left out: the page has its own.

    Args:
        body: The HTML of the body.
        language: The language of the article.

    Returns:
        What comes before the first chapter, and the chapters.

    """
    body = CONTENTS.sub('', body)

    for words, part in PARTS[language].items():
        body = body.replace(
            f'<p><strong>{ words }</strong>',
            f'<p class="{ part }"><strong>{ words }</strong>',
        )

    intro, *rest = CHAPTER.split(body)

    return intro, [
        Chapter(anchor, number or '', title, text)
        for anchor, number, title, text in zip(
            *(rest[start::4] for start in range(4)), strict=True,
        )
    ]


def draw_stills(
        cubes: list[Cube],
        folder: Path = STILLS,
        *,
        redraw: bool = False,
) -> None:
    """
    Draw the images that are missing.

    Args:
        cubes: The cubes to draw.
        folder: Where the images are kept.
        redraw: Draw all of them, and drop the ones of no cube.

    """
    stills = {cube.still: cube for cube in cubes}
    kept = {path.name for path in folder.glob('*.webp')}

    for name, cube in stills.items():
        if redraw or name not in kept:
            (folder / name).write_bytes(cube.draw())
            say(f'Drawn: { name } { cube.caption }')

    if redraw:
        for name in kept - set(stills):
            (folder / name).unlink()
            say(f'Dropped: { name }')


def check_stills(articles: list[Article], folder: Path = STILLS) -> None:
    """
    Refuse to go on without an image.

    Args:
        articles: The articles.
        folder: Where the images are kept.

    Raises:
        ArticleError: When one is missing, saying what to do.

    """
    missing = (
        [] if (folder / HERO.still).is_file() else [HERO.caption]
    )
    missing += [
        f'{ article.language }/{ article.slug }: { cube.caption }'
        for article in articles
        for cube in article.cubes
        if not (folder / cube.still).is_file()
    ]

    if missing:
        msg = '\n'.join((
            'Missing images:', *missing,
            'Run "python build.py" where there is a GPU, then commit stills/',
        ))
        raise ArticleError(msg)


def write_site(
        articles: list[Article],
        public: Path = PUBLIC,
        stills: Path = STILLS,
) -> None:
    """
    Write the whole site, in place of the former one.

    Args:
        articles: The articles, the latest first.
        public: Where it is written.
        stills: Where the images are kept.

    """
    pages = templates()

    if public.exists():
        shutil.rmtree(public)

    shutil.copytree(ROOT / 'static', public / 'static')
    (public / 'stills').mkdir()
    shutil.copy(stills / HERO.still, public / 'stills')

    for article in articles:
        folder = public / article.language / article.slug
        (folder / 'cubes').mkdir(parents=True)
        intro, chapters = read_chapters(
            render_text(article, pages), article.language,
        )
        (folder / 'index.html').write_text(
            pages.get_template('article.html').render(
                article=article, language=article.language,
                text=TEXTS[article.language],
                intro=intro, chapters=chapters,
            ), encoding='utf-8',
        )

        for number, cube in enumerate(article.cubes, 1):
            shutil.copy(stills / cube.still, public / 'stills')
            (folder / 'cubes' / f'{ number }.html').write_text(
                cube.player(), encoding='utf-8',
            )

    for language, text in TEXTS.items():
        (public / language).mkdir(exist_ok=True)
        (public / language / 'index.html').write_text(
            pages.get_template('index.html').render(
                language=language, text=text, articles=[
                    article for article in articles
                    if article.language == language
                ],
            ), encoding='utf-8',
        )

    (public / 'index.html').write_text(
        pages.get_template('redirect.html').render(
            language=DEFAULT_LANGUAGE,
        ), encoding='utf-8',
    )


class SiteHandler(SimpleHTTPRequestHandler):
    """Serve the site where GitHub Pages does: under ``BASE``."""

    def translate_path(self, path: str) -> str:
        """
        Find the file of an address.

        Args:
            path: The address, without its host.

        Returns:
            The path of the file, one that is missing out of the site.

        """
        inside = path.startswith(BASE)

        return super().translate_path(
            path.removeprefix(BASE.rstrip('/')) if inside else '/missing',
        )


def serve(port: int) -> None:
    """
    Serve the site on this machine, until Ctrl-C.

    Args:
        port: The port listened to.

    """
    handler = partial(SiteHandler, directory=str(PUBLIC))

    with ThreadingHTTPServer(('127.0.0.1', port), handler) as server:
        say(f'http://127.0.0.1:{ port }{ BASE }')

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            say('Stopped')


def say(message: str) -> None:
    """
    Tell whoever runs the script something.

    Args:
        message: What is told.

    """
    sys.stdout.write(f'{ message }\n')
    sys.stdout.flush()


def every_cube(articles: list[Article]) -> Iterator[Cube]:
    """
    Go through the cubes of every article.

    Args:
        articles: The articles.

    Yields:
        Each cube.

    """
    for article in articles:
        yield from article.cubes


def main() -> None:
    """Run the command line."""
    parser = argparse.ArgumentParser(description='Build the site.')
    drawing = parser.add_mutually_exclusive_group()
    drawing.add_argument(
        '--redraw', action='store_true',
        help='draw every image again, after the rendering has changed',
    )
    drawing.add_argument(
        '--no-draw', action='store_true',
        help='fail on a missing image instead of drawing it',
    )
    parser.add_argument(
        '--serve', action='store_true', help='serve the site once built',
    )
    parser.add_argument('--port', type=int, default=8042)
    arguments = parser.parse_args()

    try:
        articles = read_articles()

        if not arguments.no_draw:
            draw_stills(
                [HERO, *every_cube(articles)], redraw=arguments.redraw,
            )

        check_stills(articles)
    except ArticleError as error:
        sys.exit(str(error))

    write_site(articles)
    say(f'{ len(articles) } article(s) written in { PUBLIC }')

    if arguments.serve:
        serve(arguments.port)


if __name__ == '__main__':
    main()
