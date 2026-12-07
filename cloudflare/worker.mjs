// Site www.exit.club sur Cloudflare : fichiers statiques + 2 petites fonctions /api.
// Les fonctions gardent leur format Vercel (req, res) : un adaptateur les fait tourner ici.
import marches from "../api/marches.js";
import predictions from "../api/predictions.js";

const SECURITE = {
  "Strict-Transport-Security": "max-age=31536000",
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "SAMEORIGIN",
  "Referrer-Policy": "strict-origin-when-cross-origin",
};

function adapter(handler) {
  return async (request) => {
    const headers = new Headers(SECURITE);
    let status = 200;
    let body = null;
    const res = {
      setHeader: (k, v) => headers.set(k, String(v)),
      status(c) { status = c; return res; },
      json(o) { headers.set("Content-Type", "application/json; charset=utf-8"); body = JSON.stringify(o); return res; },
      end(t) { if (t !== undefined) body = t; return res; },
    };
    const req = { method: request.method, url: request.url, headers: Object.fromEntries(request.headers) };
    await handler(req, res);
    return new Response(request.method === "HEAD" ? null : body, { status, headers });
  };
}

const ROUTES = { "/api/marches": adapter(marches), "/api/predictions": adapter(predictions) };

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    // exit.club (sans www) renvoie vers www.exit.club, comme avant.
    if (url.hostname === "exit.club") {
      url.hostname = "www.exit.club";
      return Response.redirect(url.toString(), 301);
    }
    // Adresse simple à donner aux candidats : www.exit.club/adherer mène au paiement de l'adhésion.
    if (url.pathname === "/adherer" || url.pathname === "/adherer/") {
      return Response.redirect("https://app.exit.club/adhesion" + url.search, 302);
    }
    const route = ROUTES[url.pathname];
    if (route) return route(request);
    if (url.pathname.startsWith("/api/") || url.pathname.startsWith("/_build/") || url.pathname === "/sheet" || url.pathname === "/sheet.html") {
      return new Response("Page introuvable.", { status: 404, headers: { ...SECURITE, "Cache-Control": "no-store", "X-Robots-Tag": "noindex" } });
    }
    return env.ASSETS.fetch(request);
  },
};
