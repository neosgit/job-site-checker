const { JSDOM } = require('jsdom');
const fs = require('fs');
const url = process.argv[2];
const html = process.argv[3];

const dom = new JSDOM(html, { url, runScripts: 'dangerously', pretendToBeVisual: true });
dom.window.HTMLFormElement.prototype.submit = function() {
    const action = this.getAttribute('action') || url;
    console.log(`Bypass URL captured: ${action}`);
    process.exit(0);
};
setTimeout(() => { process.exit(1); }, 5000);
