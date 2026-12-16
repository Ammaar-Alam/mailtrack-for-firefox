// Zen reloads Gmail before the new tab can receive the dashboard sign-in
async function rememberLogin(sender, event, hash, data) {
  if (!hash || sender?.id !== browser.runtime.id || sender.frameId !== 0) return
  const key = "login:" + hash
  if (event === "userLoggedIn" && sender.url.startsWith("https://mailsuite.com/")) {
    if (!data?.loggedIn) return browser.storage.session.remove(key)
    if (!data.jwt) return
    await browser.storage.session.set({ [key]: { hash, jwt: data.jwt } })
    return new URL(sender.url).pathname.endsWith("/dashboard/welcome")
  }
  if (event === "jwtRefreshed" && sender.url.startsWith("https://mail.google.com/") && data) {
    await browser.storage.session.set({ [key]: { hash, jwt: data } })
  }
}

async function withLogins(sender, users) {
  if (sender?.id !== browser.runtime.id || !sender.url?.startsWith("https://mail.google.com/")) return users
  const entries = await browser.storage.session.get(null)
  for (const [key, login] of Object.entries(entries)) {
    if (key.startsWith("login:") && !users.some(user => user.hash === login.hash)) users.push(login)
  }
  return users
}
