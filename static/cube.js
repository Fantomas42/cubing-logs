'use strict';

// A browser gives a page few WebGL contexts: one cube is open at a time.
let shut = null;

// The page around the player already says its title. A margin would stick
// out of the body, whose height is the one of the frame.
const FITTED = 'body { padding: 0 0 1rem; background: none; }'
    + ' h1 { display: none; } .player { margin: 0 auto; }';

function fit(frame) {
    const inside = frame.contentDocument;
    const style = inside.createElement('style');

    style.textContent = FITTED;
    inside.head.append(style);

    // The frame has no scroll bar of its own: it is as high as the player
    new ResizeObserver(() => {
        frame.style.height = `${Math.ceil(inside.body.offsetHeight)}px`;
    }).observe(inside.body);
}

function open(link) {
    shut?.();

    const figure = link.closest('.cube');
    const frame = document.createElement('iframe');
    const close = document.createElement('button');

    frame.title = link.querySelector('img').alt;
    frame.addEventListener('load', () => fit(frame), { once: true });
    frame.src = link.href;

    close.type = 'button';
    close.className = 'close';
    close.textContent = link.dataset.close;
    close.addEventListener('click', () => {
        shut();
        link.focus();
    });

    link.hidden = true;
    link.after(frame, close);
    figure.classList.add('open');
    frame.focus();
    figure.scrollIntoView({ block: 'nearest' });

    shut = () => {
        frame.remove();
        close.remove();
        link.hidden = false;
        figure.classList.remove('open');
        shut = null;
    };
}

document.addEventListener('click', (event) => {
    const link = event.target.closest('a.still');

    // A click asking for a new tab still gets one
    if (!link || event.button || event.ctrlKey || event.metaKey
        || event.shiftKey || event.altKey) {
        return;
    }

    event.preventDefault();
    open(link);
});
