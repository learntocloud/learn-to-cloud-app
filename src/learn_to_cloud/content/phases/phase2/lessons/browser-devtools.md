Every page you open in a browser is a stack of HTTP requests. The browser's
developer tools show each one: where it went, what came back, and how long it
took. When a web app breaks, this is often the fastest way to see whether the
problem is the page, the API, or the network.

You need Chrome, Edge, or Firefox. The steps below use Chrome. Edge is almost
the same, and Firefox uses similar names.

## Open the Network tab

Go to [learntocloud.guide](https://learntocloud.guide). You can also use
`https://example.com` if you want a tiny page.

Open DevTools with `F12`, or `Ctrl+Shift+I` on Windows and Linux. On macOS,
press `Cmd+Option+I`. Select the **Network** tab.

The list is probably empty. That is expected. DevTools only records while it
is open. Reload the page with DevTools open, and the requests fill in.

## Read the request list

Each row is one request. The first is usually the HTML document. The rest are
the files it pulls in: CSS, JavaScript, images, fonts, and API calls. These
columns matter most:

| Column | What it tells you |
| --- | --- |
| Status | The HTTP status code, such as `200`, `304`, `404`, or `500`. |
| Type | What came back: `document`, `script`, `stylesheet`, `fetch`, and so on. |
| Size | How much was transferred. "(memory cache)" or "(disk cache)" means nothing came over the network. |
| Time | Total time for that request. |
| Waterfall | A bar showing when the request started and finished, next to the others. |

Status codes are where I look first. Anything in the `4xx` range is a client
problem, such as a wrong path or missing login. Anything in `5xx` is a server
problem. A red row usually means it failed, or never got a response at all.

The waterfall shows you the order. Long bars that start late are often waiting
on something else to load first.

## Look inside one request

Click a row. A panel opens with tabs:

- **Headers.** The request URL, method, and status. Below that are the
  request headers your browser sent and the response headers the server sent
  back. Look for `content-type`, `cache-control`, and `server`.
- **Response.** The raw body the server returned. For an API call, this is
  usually JSON. **Preview** shows the same thing formatted.
- **Timing.** The phases of the request: queueing, DNS lookup, initial
  connection, SSL, waiting for the server, and content download.

Timing ties straight back to this phase. A long DNS lookup points to DNS. A
long initial connection or SSL phase points to the network or TLS. A long
"waiting for server response" means the server itself was slow.

## Useful switches

Three controls at the top of the Network tab save a lot of confusion:

- **Fetch/XHR filter.** Shows only API calls made by JavaScript. On a modern
  app, this is where the real data moves. Other filters, such as **Doc** and
  **JS**, work the same way.
- **Preserve log.** Keeps the list when the page navigates or redirects.
  Without it, a login redirect wipes out the request you wanted to see.
- **Disable cache.** Makes the browser fetch everything fresh while DevTools
  is open. Turn it on when you changed something and the page "did not
  update."

## Copy as cURL

Right-click any request and choose **Copy**, then **Copy as cURL**. On
Windows, Chrome shows two choices; pick **Copy as cURL (bash)**. DevTools
copies a full `curl` command with the same URL, method, and headers. Paste it
into a terminal to replay the request outside the browser:

```bash
curl -I https://example.com
```

That is a small version. The copied one will be much longer. This is great
for testing an API, or for showing that a failure is on the server and not in
your browser.

> [!WARNING]
> A copied cURL command can include your cookies and auth tokens. Anyone with
> it can act as you. Never paste it into a public issue, chat, or forum. Remove
> the cookies (Chrome puts them after `-b`) and the `authorization` header
> before you share it.

Try that workflow once on a live page: reload with the Network tab open,
check the main document status code, filter to Fetch/XHR, open one
request's Headers and Timing, and copy it as cURL locally without
sharing it. You now have the full toolkit from IP and DNS up through
HTTP, TLS, `curl`, and DevTools. Next, put that sequence to work in the
Networking Lab verification.

For the full reference, see the
[Chrome DevTools Network docs](https://developer.chrome.com/docs/devtools/network).
