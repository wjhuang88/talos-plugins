function (url, origin, click) {
    'use strict';
    if (document.URL !== url || self.origin !== origin ||
        document.readyState !== 'complete' || document.visibilityState !== 'visible' ||
        this.ownerDocument !== document || !this.isConnected ||
        !(this instanceof HTMLButtonElement) || this.id !== 'increment' ||
        this.type !== 'button' || this.textContent !== 'Increment' ||
        this.childNodes.length !== 1 || this.firstChild.nodeType !== Node.TEXT_NODE ||
        this.attributes.length !== 2 || this.labels.length !== 0 ||
        this.parentElement !== document.body || this.matches(':disabled') ||
        !this.checkVisibility({opacityProperty: true, visibilityProperty: true})) {
        return false;
    }
    const r = this.getBoundingClientRect();
    if (document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) !== this) {
        return false;
    }
    if (click) HTMLButtonElement.prototype.click.call(this);
    return true;
}
