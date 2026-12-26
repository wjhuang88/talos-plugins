(() => {
    'use strict';
    const original = document;
    const counter = original.getElementById('count');
    if (!(counter instanceof HTMLOutputElement) ||
        original.visibilityState !== 'visible' || original.readyState !== 'complete') {
        return false;
    }
    let active = true;
    const revoke = () => { active = false; };
    original.addEventListener('visibilitychange', revoke, true);
    window.addEventListener('pagehide', revoke, true);
    // Cross-origin children cannot see the embedding element. Keep its
    // original object in the top world and check it on either side of a call.
    const owners = Array.from(original.querySelectorAll('iframe'));
    if (owners.length !== (window === top ? 2 : 0)) return false;
    const visible = (owner) => {
        if (owner.ownerDocument !== original || owner.parentElement !== original.body ||
            !owner.isConnected || owner.attributes.length !== 2 ||
            !owner.checkVisibility({opacityProperty: true, visibilityProperty: true})) {
            return false;
        }
        const r = owner.getBoundingClientRect();
        if (r.left < 0 || r.top < 0 || r.width < 1 || r.height < 1 ||
            r.right > innerWidth || r.bottom > innerHeight) return false;
        return original.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) === owner;
    };
    // Only counter text should change. Retire a modified, detached or
    // relabelled button as a stale element, even if it is later restored.
    // Other layout changes can obscure a child from outside its own world.
    const button = original.getElementById('increment');
    let stale = false;
    const guard = original.getElementById('misses');
    const observer = new MutationObserver(changes => {
        for (const change of changes) {
            if (change.type === 'childList' && (change.target === counter || change.target === guard)
                && [...change.addedNodes, ...change.removedNodes].every(n => n.nodeType === Node.TEXT_NODE)) continue;
            const nodes = [...change.addedNodes, ...change.removedNodes];
            if ((change.type === 'characterData' && change.target.parentNode === button) ||
                (change.target === button && change.attributeName === 'disabled') ||
                (nodes.length && nodes.every(n =>
                    n === button || (n instanceof HTMLButtonElement && n.isEqualNode(button)) ||
                    (n instanceof HTMLLabelElement && n.htmlFor === 'increment' &&
                     n.attributes.length === 1 && !n.childElementCount)))) {
                stale = true;
            } else {
                revoke();
            }
        }
    });
    observer.observe(original, {
        childList: true, subtree: true, attributes: true, characterData: true
    });
    Object.defineProperty(globalThis, 'currentButton', { value: node => !stale && node === button });
    const current = () => active && document === original && owners.every(visible) &&
        original.visibilityState === 'visible' && original.readyState === 'complete';
    Object.defineProperty(globalThis, 'currentFixture', { value: current });
    Object.defineProperty(globalThis, 'fixtureCount', { value: () => {
        if (!current() || counter.ownerDocument !== original ||
            counter.parentElement !== original.body || !counter.isConnected ||
            counter.childNodes.length !== 1 || counter.firstChild.nodeType !== Node.TEXT_NODE) {
            return null;
        }
        const match = /^Counter: (0|[1-9][0-9]?)$/.exec(counter.textContent);
        return match ? Number(match[1]) : null;
    }});
    return globalThis.fixtureCount() === 0;
})()
