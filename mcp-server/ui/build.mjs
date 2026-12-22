// Inlines the bundled app into index.html so the MCP resource is a single self-contained document.
import { readFileSync, writeFileSync } from 'node:fs';
const html = readFileSync(new URL('./index.html', import.meta.url), 'utf8');
const js = readFileSync(new URL('./app.bundle.js', import.meta.url), 'utf8');
writeFileSync(new URL('./panel.html', import.meta.url), html.replace('/* APP_BUNDLE */', () => js.replaceAll('</script', '<\\/script')));
console.log('panel.html written');
