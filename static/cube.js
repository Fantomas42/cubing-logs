'use strict';

/*
 * One player for the page. Where there is room it stays beside the text;
 * elsewhere it opens under the row of the cube that was asked for. The page
 * of the cube, in a frame, only draws: every control is out here.
 */
const FITTED = 'html, body, main { height: 100%; }'
    + ' body { padding: 0; overflow: hidden; background: none; }'
    + ' h1, .bar, .moves { display: none !important; }'
    + ' .player, .stages, .stage { margin: 0; height: 100%; max-width: none !important; }'
    + ' .stages { align-items: center; } .stage { display: grid; place-items: center; }'
    + ' :root { font-size: ' + getComputedStyle(document.documentElement).fontSize + '; }'
    + ' .stage > canvas { width: min(100vw - 3rem, 100vh - 3rem); border-radius: 0; }'
    + ' .stage > canvas:focus-visible { outline: 3px solid #0a0a0a; outline-offset: -6px; }';

const wide = matchMedia('(min-width: 75rem)');
const room = document.querySelector('.room');
const player = document.querySelector('.player');
const part = name => player.querySelector(name);
const field = part('.field');
const poster = part('.field img');
const keys = part('.keys');
const slider = part('input');
const words = player.dataset;

let figure = null;
let frame = null;
let engine = null;
let slow = false;

function unload() {
    frame?.remove();
    frame = null;
    engine = null;
    poster.style.visibility = '';
}

// Shows a cube, without a WebGL context yet
function show(next) {
    unload();
    figure?.classList.remove('shown');
    figure = next;
    figure.classList.add('shown');

    const still = figure.querySelector('img');
    const moves = [...figure.querySelectorAll('.moves li')];

    poster.src = still.src;
    poster.alt = still.alt;
    part('.name').textContent = still.alt;
    keys.replaceChildren(...moves.map((move, i) => {
        const item = document.createElement('li');
        const key = document.createElement('button');

        key.type = 'button';
        key.textContent = move.textContent;
        key.title = move.dataset.told;
        key.addEventListener('click', () => use(() => {
            const { start, duration } = engine.recording.views[0].moves[i];

            engine.seek(start);
            engine.stopAt = start + duration;
            engine.play();
        }));
        item.append(key);
        return item;
    }));
    keys.classList.toggle('long', moves.length > 14);
    player.classList.toggle('free', !moves.length);
    player.hidden = false;
    slider.value = 0;
    tell(0, 0, false);
}

// Does something with the engine, once it is there and has drawn
function use(act) {
    if (engine) {
        act();
        return;
    }

    unload();
    const mine = document.createElement('iframe');
    frame = mine;
    frame.title = poster.alt;
    frame.addEventListener('load', () => {
        const inside = mine.contentWindow;
        const style = inside.document.createElement('style');

        style.textContent = FITTED;
        inside.document.head.append(style);

        const wait = () => {
            if (frame !== mine) {
                return;
            }

            const found = inside.cubingPlayers?.[0];

            if (found && !found.dirty) {
                engine = found;
                const pass = engine.pass.bind(engine);
                engine.pass = delta => pass(slow ? delta / 2 : delta);
                engine.time = 0;
                poster.style.visibility = 'hidden';
                act();
                requestAnimationFrame(follow);
            } else {
                requestAnimationFrame(wait);
            }
        };

        wait();
    }, { once: true });
    frame.src = figure.querySelector('.still').href;
    field.prepend(frame);
}

// What the keys, the words and the slider say of a moment
function tell(time, end, playing) {
    const moves = engine?.recording.views[0].moves ?? [];
    const all = [...keys.children];
    let current = -1;

    all.forEach((item, i) => {
        const { start = 1, duration = 0 } = moves[i] ?? {};
        const done = clamp((time - start) / duration);

        item.style.setProperty('--done', moves[i] ? done : 0);
        if (moves[i] && time >= start && done < 1) {
            current = i;
        }
    });
    all.forEach((item, i) => {
        item.classList.toggle('current', i === current);
    });

    const [name, told] = player.querySelectorAll('.now > *');
    const over = end > 0 && time >= end - 0.001;
    // Between two moves, the next one is the one to read
    const next = current < 0
        ? moves.findIndex(move => move.start >= time - 0.001) : current;
    const shown = over ? -1 : Math.max(next, 0);
    const key = all[shown]?.firstChild;

    name.textContent = key?.textContent ?? '';
    told.textContent = !all.length ? words.free
        : over ? words.done : key.title;

    const toggle = part('.play');
    toggle.textContent = playing ? words.pause : words.play;
    player.classList.toggle('playing', playing);

    if (end) {
        slider.value = time / end;
    }
    slider.style.setProperty('--done', end ? time / end : 0);
}

const clamp = value => Math.min(Math.max(value, 0), 1);

function follow() {
    if (engine) {
        tell(Math.max(engine.time, 0), engine.end, engine.playing);
        requestAnimationFrame(follow);
    }
}

function start() {
    use(() => engine.end && engine.play());
}

/* Where the player stands. */

function shut() {
    unload();
    figure?.classList.remove('shown');
    figure = null;
    player.hidden = true;
}

function settle() {
    shut();
    room.append(player);

    if (wide.matches) {
        read();
    }
}

part('.play').addEventListener('click', () => use(() => engine.switch()));
part('.back').addEventListener('click', () => use(() => engine.hop(-1)));
part('.on').addEventListener('click', () => use(() => engine.hop(1)));
part('.again').addEventListener('click', () => use(() => {
    engine.pause();
    engine.seek(0);
}));
part('.front').addEventListener('click', () => use(() => engine.frame()));
part('.slow').addEventListener('click', ({ currentTarget }) => {
    slow = !slow;
    currentTarget.setAttribute('aria-pressed', String(slow));
});
part('.close').addEventListener('click', () => {
    const link = figure.querySelector('.still');

    shut();
    link.focus();
});
slider.addEventListener('input', () => {
    const share = Number(slider.value);

    use(() => {
        engine.pause();
        engine.seek(share * engine.end);
    });
});

document.addEventListener('click', event => {
    const link = event.target.closest('a.still');

    // A click asking for a new tab still gets one
    if (!link || event.button || event.ctrlKey || event.metaKey
        || event.shiftKey || event.altKey) {
        return;
    }

    event.preventDefault();
    const asked = link.closest('.cube');

    if (!wide.matches) {
        // Moved with a frame inside, it would load it again
        unload();
        asked.closest('.cubes').after(player);
    }

    if (asked !== figure) {
        show(asked);
    }
    followed = reading;

    start();

    if (!wide.matches) {
        player.scrollIntoView({ block: 'nearest' });
    }
});

/* The chapter being read. */

const chapters = [...document.querySelectorAll('.chapter')];
let reading;
// The chapter the player beside the text is at: late while it is used
let followed = null;

function read() {
    const line = innerHeight * 0.4;
    const chapter = chapters.findLast(
        one => one.getBoundingClientRect().top < line,
    );

    if (chapter !== reading) {
        reading = chapter;
        document.querySelectorAll('.steps a, .contents a').forEach(link => {
            if (chapter && link.hash === `#${chapter.id}`) {
                link.setAttribute('aria-current', 'true');
            } else {
                link.removeAttribute('aria-current');
            }
        });
    }

    // The player beside the text follows it, unless it is being used, or
    // about to be: its engine takes a moment to load
    const used = frame && (!engine || engine.playing);

    if (wide.matches && !used && (chapter !== followed || !figure)) {
        followed = chapter;
        const first = (chapter ?? document).querySelector('.cube');

        if (first && first !== figure) {
            show(first);
        }
    }
}

let asked = 0;
addEventListener('scroll', () => {
    asked ||= requestAnimationFrame(() => { asked = 0; read(); });
}, { passive: true });
wide.addEventListener('change', settle);
settle();
read();
