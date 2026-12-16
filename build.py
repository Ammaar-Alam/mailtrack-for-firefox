"""Build Mailtrack for Firefox and Zen from the Chrome Web Store package."""

import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "Mailtrack-Zen.xpi"
VERSION = "12.108.0"
CRX_URL = (
    "https://clients2.google.com/service/update2/crx?response=redirect"
    "&prodversion=150.0.0.0&acceptformat=crx3&x=id%3Dndnaehgpjlnokgebbaldlmgkapkpjkkb%26uc"
)
SHA256 = "dc7d35086d79ccaee356e265e9cbab8a2b4337a0d4e6e90d80f2e2b1e9ecaf0e"


def download():
    package = ROOT / f"mailtrack-{VERSION}.crx"
    if package.exists():
        data = package.read_bytes()
    else:
        try:
            with urlopen(CRX_URL, timeout=30) as response:
                data = response.read()
        except (URLError, TimeoutError) as error:
            raise SystemExit(
                f"Could not download Mailtrack from the Chrome Web Store. {error}"
            ) from error
    if sha256(data).hexdigest() != SHA256:
        raise SystemExit(f"Checksum mismatch. Expected the original Mailtrack {VERSION} package.")
    if not package.exists():
        package.write_bytes(data)
    return BytesIO(data)


def patch(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Expected one occurrence of {old!r}")
    return source.replace(old, new)


def manifest(data):
    m = json.loads(data)
    del m["update_url"]
    m["name"] = "Mailtrack for Firefox & Zen"
    m["description"] = "Unofficial Firefox and Zen build of the Mailsuite email tracker for Gmail."
    m["browser_specific_settings"] = {"gecko": {"id": "mailtrack@zen.local"}}
    m["background"] = {"scripts": ["session.js", m["background"]["service_worker"]]}

    # Hook Gmail before the page can capture XMLHttpRequest
    hook = "scripts/bundles/gmail.inject.bundle.js"
    m["content_scripts"][0].update(js=[hook], world="MAIN")
    m["web_accessible_resources"][0]["resources"].remove(hook)
    return json.dumps(m, indent=2).encode()


def background(js):
    for action in ("BLOCK", "REDIRECT"):
        js = patch(
            js, "chrome.declarativeNetRequest.RuleActionType." + action, json.dumps(action.lower())
        )
    js = patch(js, ",buttons:g", "")
    js = patch(js, ",chrome.notifications.onButtonClicked.addListener(tvr)", "")
    js = patch(js, "chrome.runtime.requestUpdateCheck(", "chrome.runtime.requestUpdateCheck?.(")

    # Close the setup tab even if another window has focus
    js = patch(
        js, 'openOrFocusEmailTab",value:function(e)', 'openOrFocusEmailTab",value:function(e,sender)'
    )
    js = patch(js, "this.getActiveTab()", "sender.tab")
    js = patch(
        js,
        'sendMessageToAllGmailTabs",value:function(e,t,r){',
        'sendMessageToAllGmailTabs",value:function(e,t,r,sender){'
        "rememberLogin(sender,e,t,r).then(refresh=>{if(refresh)this.refreshGmail()});",
    )

    # Returning a promise on Firefox overrides the callback with a boolean
    js = patch(
        js,
        'getUsersJwtFromActiveTabs",value:function(e,t){',
        'getUsersJwtFromActiveTabs",value:function(e,reply){'
        "const t=users=>withLogins(e,users).then(reply,()=>reply(users));",
    )
    return patch(
        js,
        "jwt:t[1]}})),[2,!0]}})}).call(this)",
        "jwt:t[1]}})),[2,!0]}})}).call(this).catch(()=>t([])),!0",
    )


def convert(name, data):
    if name == "manifest.json":
        return manifest(data)
    if name == "styles/style.css":
        return data.replace(b"chrome-extension://__MSG_@@extension_id__/", b"../")
    if not name.endswith(".js"):
        return data

    # Go directly to the installer's Continue to Google link
    js = data.decode().replace("/getting-started", "/dashboard/welcome")
    js = js.replace("chrome.storage.sync||chrome.storage.local", "chrome.storage.local")
    if name == "background.bundle.js":
        js = background(js)
    elif name.endswith("/setup.bundle.js"):
        # A dismissed activation prompt must not suppress a fresh sign-in
        js = patch(
            js,
            "(Y=x(t)).setDisabled(!1),Q.persist(Y)",
            "(Y=x(t)).setDisabled(!1),Y.setConnectionStatus(s.reconnecting),"
            'chrome.storage.local.remove(Y.getMail()+"_activationCloseCount").then(()=>Q.persist(Y))',
        )
    elif name.endswith("/dashboard.bundle.js"):
        # Zen can open the welcome page without an opener
        js = patch(
            js,
            "if(!window.opener)return[2]",
            'if(!window.opener&&!location.pathname.endsWith("/dashboard/welcome"))return[2]',
        )
    elif name.endswith("/gmail.end.bundle.js"):
        # Use Mailtrack's background transport outside Gmail's cookie partition
        js = patch(js, 'a=(i=!(r=uI())||lW(r))?"Content script":"Background"', 'i=!1,a="Background"')
    elif name.endswith("/videoMessages.bundle.js"):
        js = patch(
            js,
            '"Failed to fetch"===e.response.error',
            '["Failed to fetch","NetworkError when attempting to fetch resource."].includes(e.response.error)',
        )
    return js.encode()


def build():
    temp = OUTPUT.with_suffix(".tmp.xpi")
    with ZipFile(download()) as crx, ZipFile(temp, "w") as out:
        for name in sorted(crx.namelist()):
            if name.endswith("/") or name.startswith("_metadata/"):
                continue
            if name in {"scripts/gmail.js", "scripts/bundles/background.bundle.js"}:
                continue
            out.writestr(ZipInfo(name), convert(name, crx.read(name)), ZIP_DEFLATED)
        out.writestr(ZipInfo("session.js"), (ROOT / "session.js").read_bytes(), ZIP_DEFLATED)
    temp.replace(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build()
