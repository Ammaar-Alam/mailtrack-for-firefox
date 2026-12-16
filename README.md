# Mailtrack for Firefox and Zen

I made this because I was annoyed that [Mailtrack](https://mailsuite.com/) didn't work in Firefox. I use Zen, and I wanted the same green checkmarks in Gmail that I had in Arc.

This builds a Firefox add-on from the [Mailsuite Chrome extension](https://chromewebstore.google.com/detail/ndnaehgpjlnokgebbaldlmgkapkpjkkb). You sign in with Google and keep your existing Mailtrack plan and activity history.

> [!IMPORTANT]
> The add-on is unsigned. Firefox and Zen remove it when you quit the browser. Keep the XPI and load it again next time.

## Get started

Download and unzip the [source](https://github.com/Ammaar-Alam/mailtrack-for-firefox/archive/refs/heads/main.zip). From that folder, run the following with Python 3.

```sh
python3 build.py
```

The script downloads Mailtrack **12.108.0** from the Chrome Web Store, verifies its SHA-256 checksum, and creates `Mailtrack-Zen.xpi`. You don't need Chrome or any Python packages.

1. Save any open Gmail drafts. Mailtrack refreshes Gmail during setup.
2. Open `about:debugging#/runtime/this-firefox` in Firefox or Zen.
3. Choose **Load Temporary Add-on** and select `Mailtrack-Zen.xpi`.
4. Sign in with the Google account you use for Mailtrack. If setup doesn't open, go to [Mailsuite’s welcome page](https://mailsuite.com/en/dashboard/welcome).

Open Gmail and check the Mailsuite menu for **Mailsuite enabled**. Send a message as usual, then look in **Sent** or [Email tracking](https://mailsuite.com/en/dashboard/all). To test an open, use a different inbox in a browser without Mailtrack. [Mailtrack filters out your own opens](https://mailsuite.com/hc/en-us/articles/360005927358-Emails-you-send-to-yourself-are-not-tracked).

## What works

| Browser | Tested on macOS |
| --- | --- |
| Zen 1.26b | Google sign-in, existing plan and history, Gmail compose, tracked delivery, live open activity |
| Firefox 162.0.1 | Add-on startup, popup, Gmail script loading on a test page, and background messaging |

Both browsers accepted test notifications. For desktop alerts, enable them in [Mailsuite settings](https://mailsuite.com/en/dashboard/settings/notifications) and allow your browser to show notifications in your OS. Chrome’s extra mute buttons aren't available.

## How it works

`build.py` adapts the background worker, Gmail page script, and network rules for Firefox. `session.js` keeps the sign-in handoff in browser session storage across Gmail reloads. The converter runs locally. The add-on still connects to Gmail and Mailsuite.

The first build caches the verified `.crx` for offline rebuilds. If the Chrome Web Store serves a different version, a fresh build stops with a checksum error. The generated add-on doesn't update itself.

Run `node --test session.test.js` with Node.js 20 or newer to check the sign-in handoff.

This is an unofficial project. Mailtrack and Mailsuite are products of Mailsuite S.L.
