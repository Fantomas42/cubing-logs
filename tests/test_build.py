"""Tests of the site, and of what its articles teach."""
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

from cubing_algs import VCube
from cubing_algs import masks

import build

PATH = Path('articles/fr/essai.md')
HEADER = '---\ntitle: Essai\ndescription: Un essai\ndate: 2026-01-01\n---\n'
SEXY = "moves: R U R' U'\ncaption: Essai\n"


class Links(HTMLParser):
    """Gather the addresses a page points at."""

    def __init__(self) -> None:
        """Start with none."""
        super().__init__()
        self.found: list[str] = []

    def handle_starttag(
            self, tag: str, attrs: list[tuple[str, str | None]],
    ) -> None:
        """Keep the addresses of a tag."""
        del tag
        self.found += [
            value for name, value in attrs if name in {'href', 'src'} and value
        ]


class FolderTestCase(unittest.TestCase):
    """A test writing files in a folder of its own."""

    def setUp(self) -> None:
        """Make the folder."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def write_article(self, text: str) -> Path:
        """
        Write an article.

        Returns:
            Its path.

        """
        path = self.folder / 'fr' / 'essai.md'
        path.parent.mkdir(exist_ok=True)
        path.write_text(HEADER + text, encoding='utf-8')

        return path


class ReadCubeTestCase(unittest.TestCase):
    """Tests of the ``cube`` block."""

    def test_moves_solve_the_cube_without_setup(self) -> None:
        """A block with nothing but moves starts where they come from."""
        cube = build.read_cube(SEXY, PATH, 1)
        played = cube.start

        self.assertFalse(played.is_solved)
        self.assertEqual(played.orientation, 'DF')
        played.rotate(cube.moves)
        self.assertTrue(played.is_solved)

    def test_empty_setup_is_the_solved_cube(self) -> None:
        """An empty setup is not a missing one."""
        cube = build.read_cube(f'setup:\n{ SEXY }', PATH, 1)

        self.assertTrue(cube.start.is_solved)

    def test_options(self) -> None:
        """The options go to the outputs taking them, read as they should."""
        cube = build.read_cube(
            f'{ SEXY }material: glass\nspeed: 2\n', PATH, 1,
        )
        still = cube.look(build.STILL_OPTIONS, build.STILL_LOOK)
        player = cube.look(build.PLAYER_OPTIONS, build.PLAYER_LOOK)

        self.assertEqual(still, {
            'image_size': 900, 'palette': 'acid', 'material': 'glass',
        })
        self.assertEqual(player, {
            'speed': 2.0, 'loop': 1, 'image_size': 900, 'hold_end': 0,
            'palette': 'acid', 'material': 'glass',
        })

    def test_mask_is_seen_by_the_reader(self) -> None:
        """A mask is written on the solved cube, as the reader holds it."""
        for orientation in ('UF', 'DF', 'FR'):
            with self.subTest(orientation=orientation):
                cube = build.read_cube(
                    f'setup:\norientation: { orientation }\n'
                    f'mask: L1_MASK\n{ SEXY }', PATH, 1,
                )
                seen = VCube(cube.options['mask'], check=False)
                seen.rotate(' '.join(cube.start.history))

                self.assertEqual(
                    seen.state, masks.L1_MASK.replace('0', '2'),
                )

    def test_masks_are_joined(self) -> None:
        """Two masks light what any of them does."""
        self.assertEqual(
            build.read_mask('F2L_MASK | OLL_MASK'),
            masks.F2L_LL_MASK.replace('0', '2'),
        )

    def test_codes_of_a_mask_are_kept(self) -> None:
        """A mask written code by code is left as its author wants it."""
        for code in '03':
            self.assertEqual(build.read_mask(code * 54), code * 54)

    def test_mistakes(self) -> None:
        """What means nothing is refused, with its article and its line."""
        for line, said in (
                ('colour: red', 'Unknown key "colour"'),
                ('material: wood', 'Unknown material "wood"'),
                ('mask: L9_MASK', 'Unknown mask "L9_MASK"'),
                ('speed: fast', 'fast'),
                ('orientation: UD', ''),
                ('setup: R Q', ''),
                ('moves: R', 'given twice'),
                ('nothing', 'expected "key: value"'),
        ):
            with self.subTest(line=line):
                with self.assertRaises(build.ArticleError) as caught:
                    build.read_cube(f'{ SEXY }{ line }\n', PATH, 10)

                self.assertTrue(
                    str(caught.exception).startswith(f'{ PATH }:12: '),
                    str(caught.exception),
                )
                self.assertIn(said, str(caught.exception))

    def test_move_without_words(self) -> None:
        """A move the player could not describe is refused, with its line."""
        for move in ('3Rw', '2R', 'R . U'):
            with (
                self.subTest(move=move),
                self.assertRaisesRegex(
                    build.ArticleError, ':11: no words for the move',
                ),
            ):
                build.read_cube(f'caption: Essai\nmoves: { move }\n', PATH, 10)

    def test_moves_in_words(self) -> None:
        """A move is told by what turns, and how."""
        for move, told in (
                ('R', 'la droite, un quart de tour'),
                ("U'", 'le dessus, un quart, sens inverse'),
                ('F2', 'le devant, un demi-tour'),
                ('Rw2', 'la droite, sur deux couches, un demi-tour'),
                ("r'", 'la droite, sur deux couches, un quart, sens inverse'),
                ('M', 'la tranche du milieu, comme L, un quart de tour'),
                ('y', 'tout le cube, comme U, un quart de tour'),
        ):
            with self.subTest(move=move):
                self.assertEqual(build.tell_move(move, 'fr'), told)

    def test_every_language_has_its_words(self) -> None:
        """A language of the interface has all that goes with it."""
        for words in (build.TURNED, build.WAYS, build.PARTS):
            self.assertEqual(set(words), set(build.TEXTS))

    def test_player_can_be_driven(self) -> None:
        """The library still has what ``cube.js`` drives and restyles."""
        page = build.read_cube(SEXY, PATH, 1).player()

        for needed in (
                'globalThis.cubingPlayers = players', 'this.recording',
                'views[0]', 'this.dirty', 'this.stopAt', 'this.playing',
                'this.time', 'this.end', 'move.start + move.duration',
                '\n    switch() {', '\n    play() {', '\n    pause() {',
                '\n    seek(time) {', '\n    hop(way) {', '\n    frame() {',
                '\n    pass(delta) {', "class: 'player'", "class: 'stages'",
                "class: 'stage'", "class: 'bar'", "class: 'moves'",
        ):
            with self.subTest(needed=needed):
                # The whole page would be printed by assertIn
                self.assertTrue(needed in page)

    def test_caption_is_needed(self) -> None:
        """A cube nobody describes is refused."""
        with self.assertRaisesRegex(build.ArticleError, ':10: .*caption'):
            build.read_cube('moves: R\n', PATH, 10)

    def test_still_changes_with_the_picture_only(self) -> None:
        """An image is drawn again when it would not be the same."""
        still = build.read_cube(SEXY, PATH, 1).still

        for line, same in (
                ('speed: 2', True), ('voice: bass', True),
                ('material: glass', False), ('mask: L1_MASK', False),
                ('setup: R', False),
        ):
            with self.subTest(line=line):
                other = build.read_cube(f'{ SEXY }{ line }\n', PATH, 1).still
                self.assertEqual(other == still, same)


class ReadArticleTestCase(FolderTestCase):
    """Tests of the articles."""

    def test_mistake_gives_the_line_of_the_file(self) -> None:
        """The line is the one of the file, its header included."""
        path = self.write_article(f'Un\n\n```cube\n{ SEXY }oops: 1\n```\n')

        with self.assertRaisesRegex(build.ArticleError, r'essai\.md:11: '):
            build.read_article(path)

    def test_header_is_needed(self) -> None:
        """An article without a header is refused."""
        path = self.write_article('')
        path.write_text('# Essai\n', encoding='utf-8')

        with self.assertRaisesRegex(build.ArticleError, 'header'):
            build.read_article(path)

    def test_block_that_would_be_printed(self) -> None:
        """A block left open or indented is refused."""
        for text in (f'```cube\n{ SEXY }', f'  ```cube\n{ SEXY }  ```\n'):
            with (
                self.subTest(text=text),
                self.assertRaisesRegex(build.ArticleError, 'cannot be read'),
            ):
                build.read_article(self.write_article(text))


class ReadChaptersTestCase(FolderTestCase):
    """Tests of the cutting of an article."""

    def cut(self, text: str) -> tuple[str, list[build.Chapter]]:
        """
        Cut a text as an article is.

        Returns:
            What comes first, and the chapters.

        """
        article = build.read_article(self.write_article(text))

        return build.read_chapters(
            build.render_text(article, build.templates()), 'fr',
        )

    def test_chapters(self) -> None:
        """A heading opens a chapter, whose number is set apart."""
        intro, chapters = self.cut(
            'Avant\n\n[TOC]\n\n## 1. Un\n\nA\n\n### Détail\n\n## Fin\n\nB\n',
        )

        self.assertEqual(intro.strip(), '<p>Avant</p>')
        self.assertEqual(
            [(chapter.anchor, chapter.number, chapter.title)
             for chapter in chapters],
            [('1-un', '1', 'Un'), ('fin', '', 'Fin')],
        )
        self.assertIn('Détail</h3>', chapters[0].body)
        self.assertEqual(chapters[1].body.strip(), '<p>B</p>')

    def test_without_chapter(self) -> None:
        """A text without a heading is all in what comes first."""
        self.assertEqual(self.cut('Avant\n'), ('<p>Avant</p>', []))

    def test_parts(self) -> None:
        """The goal and the trap are told from the other paragraphs."""
        intro, _chapters = self.cut(
            "**Le but.** A\n\n**L'erreur classique.** B\n\n**Autre.** C\n",
        )

        self.assertEqual(re.findall(r'<p.*?>', intro), [
            '<p class="goal">', '<p class="trap">', '<p>',
        ])


class StillsTestCase(FolderTestCase):
    """Tests of the images."""

    def test_missing_image_says_what_to_run(self) -> None:
        """A missing image stops the build, and tells how to draw it."""
        article = build.read_article(
            self.write_article(f'```cube\n{ SEXY }```\n'),
        )

        with self.assertRaisesRegex(
                build.ArticleError, r'fr/essai: Essai\n.*python build\.py',
        ):
            build.check_stills([article], self.folder)

    def test_only_what_changed_is_drawn(self) -> None:
        """An image is drawn once, and again when asked to."""
        cubes = [build.read_cube(SEXY, PATH, 1)] * 2
        orphan = self.folder / 'old.webp'
        orphan.touch()

        with (
                patch.object(build.Cube, 'draw', return_value=b'x') as draw,
                patch.object(build, 'say'),
        ):
            build.draw_stills(cubes, self.folder)
            build.draw_stills(cubes, self.folder)
            self.assertEqual(draw.call_count, 1)
            self.assertTrue(orphan.exists())

            build.draw_stills(cubes, self.folder, redraw=True)
            self.assertEqual(draw.call_count, 2)
            self.assertFalse(orphan.exists())


class SiteTestCase(FolderTestCase):
    """Tests of the site, from its true articles."""

    def test_links(self) -> None:
        """Every address of the site is under its prefix, and answers."""
        public = self.folder / 'public'
        build.write_site(build.read_articles(), public)
        pages = [
            path for path in public.rglob('*.html')
            if path.parent.name != 'cubes'
        ]
        self.assertGreaterEqual(len(pages), 3)

        for page in pages:
            links = Links()
            links.feed(page.read_text(encoding='utf-8'))

            for link in links.found:
                if link.startswith(('#', 'https://')):
                    continue

                with self.subTest(page=page.name, link=link):
                    self.assertTrue(link.startswith(build.BASE))
                    target = public / link.removeprefix(build.BASE)

                    if link.endswith('/'):
                        target /= 'index.html'

                    self.assertTrue(target.is_file())

    def test_served_under_its_prefix(self) -> None:
        """The local server answers where GitHub Pages does."""
        handler = build.SiteHandler.__new__(build.SiteHandler)
        handler.directory = '/site'

        self.assertEqual(
            handler.translate_path('/cubing-logs/fr/'), '/site/fr/',
        )
        self.assertEqual(handler.translate_path('/fr/'), '/site/missing')


CENTERS = (4, 13, 22, 31, 40, 49)
TOP_CORNERS = ((8, 9, 20), (6, 18, 38), (0, 36, 47), (2, 11, 45))


def reached_steps(cube: VCube) -> list[int]:
    """
    Tell which steps of the beginner method a cube has been through.

    Args:
        cube: The cube, held any way.

    Returns:
        The numbers of the steps whose goal is reached, on its own.

    """
    state = cube.oriented_copy('DF').state
    solved = ''.join(state[center] * 9 for center in CENTERS)

    def fits(mask: str) -> bool:
        """
        Compare the facelets of a mask with the centers.

        Returns:
            True when they are all of their color.

        """
        return all(
            seen == wanted
            for seen, wanted, code in zip(state, solved, mask, strict=True)
            if code == '1'
        )

    goals = (
        fits(masks.CROSS_BOTTOM_MASK),
        fits(masks.L1_MASK),
        fits(masks.F2L_MASK),
        fits(masks.F2L_ELL_MASK),
        fits(masks.union_masks(masks.F2L_MASK, masks.CROSS_TOP_MASK)),
        all(
            {state[index] for index in corner}
            == {solved[index] for index in corner}
            for corner in TOP_CORNERS
        ),
        fits(masks.FULL_MASK),
    )

    return [step for step, reached in enumerate(goals, 1) if reached]


class BeginnerMethodTestCase(unittest.TestCase):
    """The cubes of the beginner method do what the article says."""

    def test_every_step_reaches_its_goal(self) -> None:
        """A step starts from the ones before, and leaves them done."""
        article = build.read_article(
            build.ARTICLES / 'fr' / 'methode-debutante.md',
        )
        parts = re.split(r'^## (?:(\d)\.)?', article.text, flags=re.MULTILINE)
        steps = {
            int(number): re.findall(r'data-cube="(\d+)"', text)
            for number, text in zip(parts[1::2], parts[2::2], strict=True)
            if number
        }
        self.assertEqual(list(steps), [1, 2, 3, 4, 5, 6, 7])

        for step, numbers in steps.items():
            self.assertTrue(numbers)

            for number in numbers:
                cube = article.cubes[int(number) - 1]

                with self.subTest(step=step, caption=cube.caption):
                    played = cube.start
                    before = reached_steps(played)
                    self.assertEqual(before[:step - 1], [*range(1, step)])
                    self.assertNotIn(step, before)

                    played.rotate(cube.moves)
                    self.assertEqual(
                        reached_steps(played)[:step], [*range(1, step + 1)],
                    )
