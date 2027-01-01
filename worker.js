import Negotiator from 'negotiator';

const html = 'text/html; charset=utf-8';
const markdown = 'text/markdown; charset=utf-8';
const missing = `# 404 — Page not found

This page does not exist on Roger McKenzie’s website. Check the URL or follow a link in the [portfolio guide](https://rogermckz.com/llms.txt) or [sitemap](https://rogermckz.com/sitemap.xml).
`;

function message(request, status, contentType, body) {
  return new Response(request.method === 'HEAD' ? null : body, {
    status,
    headers: { 'Content-Type': contentType, 'Vary': 'Accept', 'Cache-Control': 'no-store' }
  });
}

export default {
  async fetch(request, env) {
    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return env.ASSETS.fetch(request);
    }

    // Cloudflare serves matching assets first except at /. Asset misses also arrive here.
    const home = new URL(request.url).pathname === '/';
    const accept = request.headers.get('Accept') ?? '*/*';
    const type = new Negotiator({ headers: { accept } }).mediaType([html, markdown]);
    if (home && !type) {
      return message(request, 406, 'text/plain; charset=utf-8',
        'This page is available as text/html or text/markdown.\n');
    }

    // Separate asset paths keep cache keys and conditional requests variant-specific.
    const asset = home && type === markdown
      ? new Request(new URL('/index.md', request.url), request)
      : request;
    const response = await env.ASSETS.fetch(asset);
    if (!home && response.status !== 404) return response;
    if (response.status === 404 && type === markdown) {
      return message(request, 404, markdown, missing);
    }

    const result = new Response(response.body, response);
    result.headers.append('Vary', 'Accept');
    return result;
  }
};
