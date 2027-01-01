// Without a URL, use the actual Worker and static asset router on an ephemeral port.
import assert from 'node:assert/strict';
import { globSync } from 'node:fs';
import { createTestHarness } from 'wrangler';
import { lists, photos } from '../site/portfolio-views.js';

const canonical = 'https://rogermckz.com';
const server = process.argv[2] ? null : createTestHarness({ workers: [{ configPath: './wrangler.jsonc' }] });
const base = process.argv[2] || (await server.listen()).url;
const html = 'text/html';
const md = 'text/markdown';

async function request(path, accept, status, type, method = 'GET') {
  const label = `${method} ${path} (${accept})`;
  const response = await fetch(new URL(path, base), {
    method, headers: { Accept: accept }, redirect: 'manual', signal: AbortSignal.timeout(20000)
  });
  assert.equal(response.status, status, `${label} returned ${response.status}`);
  const contentType = response.headers.get('content-type') || '';
  if (type) assert.equal(contentType.split(';')[0], type, label);
  if (type === md) assert.match(contentType, /charset=utf-8/i, label);
  if (path.split('?')[0] === '/' || status === 404) {
    assert.match(response.headers.get('vary') || '', /(?:^|,)\s*accept\s*(?:,|$)/i, label);
  }
  const body = await response.text();
  if (method === 'HEAD') assert.equal(body, '', label);
  else if (type) assert.ok(body.trim(), label);
  return body;
}

async function checkNegotiation() {
  const unknown = '/__ora-404-probe-' + crypto.randomUUID();
  const error = await request(unknown, md, 404, md);
  assert.match(error, /^# 404/);
  assert.match(error, /does not exist.{20,}/);
  assert.match(error, /\[.+?\]\(https:\/\/rogermckz\.com\/(llms\.txt|sitemap\.xml)\)/);
  assert.doesNotMatch(error, /<html/i);
  await request(unknown, md, 404, md, 'HEAD');
  await request('/nested/unknown.html', 'text/html;q=0.3, text/markdown', 404, md);
  assert.doesNotMatch(await request(unknown, html, 404), /^# 404/);

  const markdown = await request('/', md, 200, md);
  assert.match(markdown, /^# Roger McKenzie\n/);
  assert.match(markdown, /Software engineering.*TypeScript/i);
  assert.doesNotMatch(markdown, /<html|<script/i);
  for (const { id, name } of lists.projects.items) {
    assert.ok(markdown.includes(`[${name}](${canonical}/#projects/${id})`), name);
  }
  assert.equal(await request('/index.md', '*/*', 200, md), markdown);

  const page = await request('/', html, 200, html);
  assert.match(page, /<!doctype html>/i);
  assert.match(page, /class="camera"/);
  await request('/', md, 200, md, 'HEAD');
  await request('/', html, 200, html, 'HEAD');
  for (const [accept, expected] of [
    ['*/*', html], ['text/*', html], ['text/markdown;q=0, */*', html],
    ['text/markdown;q=0.5, text/html', html], ['text/markdown, text/html', md],
    ['text/html;q=0.2, text/markdown;q=0.9', md], ['TEXT/MARKDOWN; charset=UTF-8', md],
    ['text/html;q=0, text/*', md], ['application/json', null]
  ]) {
    await request('/?test=variants', accept, expected ? 200 : 406, expected || 'text/plain');
  }
  return page;
}

function checkMetadata(page) {
  assert.match(page, /<html lang="en">/);
  assert.match(page, /<title>Roger McKenzie.*Software Engineering.*TypeScript/i);
  assert.match(page, /<h2>Software engineering with TypeScript<\/h2>/i);
  assert.match(page, /property="og:type" content="profile"/);
  assert.ok(page.includes(`property="og:url" content="${canonical}/"`));
  assert.match(page, /rel="alternate" type="text\/markdown" href="\/index.md"/);
  assert.match(page, /rel="describedby"[^>]*href="\/llms.txt"/);

  const data = JSON.parse(page.match(/<script type="application\/ld\+json">([\s\S]+?)<\/script>/)[1]);
  assert.equal(data['@context'], 'https://schema.org');
  const node = type => data['@graph'].find(entry => entry['@type'] === type);
  const profile = node('ProfilePage'), person = node('Person'), agency = node('Organization');
  assert.equal(profile.mainEntity['@id'], person['@id']);
  assert.equal(person.name, 'Roger McKenzie');
  assert.equal(person.email, 'roger@rogermckz.dev');
  assert.equal(person.url, canonical + '/');
  assert.equal(person.image, canonical + '/assets/profile.jpg');
  assert.ok(page.includes(`property="og:image" content="${person.image}"`));
  for (const term of ['Software engineering', 'TypeScript']) {
    assert.ok(profile.keywords.includes(term) && person.knowsAbout.includes(term));
  }
  assert.equal(person.worksFor['@id'], agency['@id']);
  assert.equal(agency.name, 'The Agency at UF');
  assert.equal(agency.email, 'theagency@jou.ufl.edu');
  assert.equal(agency.address['@type'], 'PostalAddress');
  for (const field of ['streetAddress','addressLocality','addressRegion','postalCode','addressCountry']) {
    assert.ok(agency.address[field], field);
  }
}

async function checkDiscovery(home) {
  const guide = await request('/llms.txt', '*/*', 200, 'text/plain');
  assert.match(guide, /^# Roger McKenzie\n\n> /);
  assert.match(guide, /## When to use this site\n+.*GET https:\/\/rogermckz\.com\/.*Accept: text\/markdown/);
  assert.match(guide, /internship, collaboration or photo request/);
  assert.match(await request('/robots.txt', '*/*', 200, 'text/plain'),
    /User-agent: \*\s+Allow: \/\s+Sitemap: https:\/\/rogermckz\.com\/sitemap\.xml/);

  // Every HTML file maps to one canonical URL under Workers' auto-trailing-slash policy.
  const paths = globSync('**/*.html', { cwd: 'site' })
    .map(file => ('/' + file.replaceAll('\\', '/')).replace(/\/index\.html$/, '/').replace(/\.html$/, ''));
  const xml = await request('/sitemap.xml', '*/*', 200, 'application/xml');
  assert.ok(Buffer.byteLength(xml) < 50 * 1024 * 1024 && paths.length <= 50000);
  const entries = [...xml.matchAll(/<url>\s*<loc>([^<]+)<\/loc>\s*<lastmod>(\d{4}-\d{2}-\d{2})<\/lastmod>\s*<\/url>/g)];
  assert.equal(xml.replace(/\s*<url>[\s\S]*?<\/url>/g, '').trim(),
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n</urlset>');
  assert.deepEqual(entries.map(([,loc]) => loc).sort(), paths.map(path => canonical + path).sort());
  for (const [,loc,date] of entries) {
    assert.equal(new Date(date).toISOString().slice(0,10), date, loc);
    assert.ok(Date.parse(date) <= Date.now(), loc);
    const path = new URL(loc).pathname;
    const page = path === '/' ? home : await request(path, html, 200, html);
    assert.ok(page.includes(`<link rel="canonical" href="${loc}">`), path);
    assert.doesNotMatch(page, /name="robots"[^>]*noindex/i);
    if (['/about', '/contact', '/privacy'].includes(path)) {
      const main = page.match(/<main>([\s\S]*?)<\/main>/)[1].replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
      assert.ok(main.length >= 500, path);
      assert.ok(guide.includes(`](${loc})`) && home.includes(`href="${path}"`), path);
      if (path === '/contact') assert.match(page, /mailto:roger@rogermckz\.dev/);
      if (path === '/privacy') assert.match(main, /Cloudflare.*Web Analytics.*session storage.*Google Docs.*YouTube/);
      console.log(`PASS ${path} (${main.length} characters)`);
    }
  }
  for (const line of guide.split('\n').filter(line => line.startsWith('- '))) {
    const [,url] = line.match(/^- \[[^\]]+\]\((https:\/\/[^)]+)\)(?:: .+)?$/);
    const target = new URL(url);
    if (target.origin === canonical) {
      assert.ok([...paths,'/index.md','/sitemap.xml'].includes(target.pathname), url);
    }
  }
  await request('/assets/profile.jpg', md, 200, 'image/jpeg', 'HEAD');
  for (const photo of photos) await request('/' + photo.src, '*/*', 200, 'image/jpeg', 'HEAD');
  console.log(`PASS ${base} — negotiation, errors, metadata, discovery and ${paths.length} canonical pages`);
}

try {
  const home = await checkNegotiation();
  checkMetadata(home);
  await checkDiscovery(home);
} finally {
  await server?.close();
}
