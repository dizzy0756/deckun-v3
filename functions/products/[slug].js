function escapeHtml(text) {
  if (!text) return '';
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

export async function onRequest(context) {
  const { request } = context;
  const url = new URL(request.url);
  const match = url.pathname.match(/^\/products\/([^/]+)$/);
  if (!match) {
    return fetch(request);
  }

  const slug = match[1];

  try {
    const apiRes = await fetch(
      `https://deckun-api.onrender.com/api/catalogue/products/${encodeURIComponent(slug)}`,
    );
    if (!apiRes.ok) throw new Error('Product not found');
    const product = await apiRes.json();

    const rawImage =
      product.primary_image_url ||
      (product.images && product.images.length
        ? product.images[0].url
        : '');
    let imageUrl = '';
    if (rawImage) {
      if (rawImage.startsWith('http')) {
        imageUrl = rawImage;
      } else if (rawImage.startsWith('/')) {
        imageUrl = `https://deckun.in${rawImage}`;
      } else {
        imageUrl = rawImage;
      }
    }
    if (!imageUrl) {
      imageUrl =
        'https://images.unsplash.com/photo-1506744038136-46273834b3fb?w=1200&h=630&fit=crop';
    }

    const title = escapeHtml(product.meta_title || product.name);
    const description = escapeHtml(product.meta_description || product.name);
    const ogUrl = `https://deckun.in/products/${escapeHtml(slug)}`;
    const ogImage = escapeHtml(imageUrl);

    const html = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="api-base" content="https://deckun-api.onrender.com/api" />
  <title>${title} - Deckun</title>
  <meta name="description" content="${description}" />
  <meta property="og:title" content="${title}" />
  <meta property="og:description" content="${description}" />
  <meta property="og:type" content="product" />
  <meta property="og:url" content="${ogUrl}" />
  <meta property="og:image" content="${ogImage}" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="${title}" />
  <meta name="twitter:description" content="${description}" />
  <meta name="twitter:image" content="${ogImage}" />
  <meta name="product-slug" content="${escapeHtml(slug)}" />
  <link rel="stylesheet" href="/css/style.css" />
</head>
<body>
  <div id="app"></div>
  <script type="module" src="/js/app.js"></script>
</body>
</html>`;

    return new Response(html, {
      headers: { 'content-type': 'text/html; charset=utf-8' },
    });
  } catch (e) {
    try {
      return await context.env.ASSETS.fetch(new URL('/index.html', request.url));
    } catch (_) {
      return new Response('Product not found', { status: 404 });
    }
  }
}
