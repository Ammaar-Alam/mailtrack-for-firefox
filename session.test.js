const assert = require("node:assert/strict")
const { readFileSync } = require("node:fs")
const { runInNewContext } = require("node:vm")
const { test } = require("node:test")

test("login survives a Gmail reload within the session and clears on logout", async () => {
  const memory = {}
  const session = {
    get: async () => memory,
    set: async values => Object.assign(memory, values),
    remove: async key => delete memory[key],
  }
  const runtime = { id: "mailtrack@zen.local" }
  const context = { browser: { runtime, storage: { session } }, URL }
  runInNewContext(readFileSync(__dirname + "/session.js", "utf8"), context)
  const { rememberLogin, withLogins } = context
  const dashboard = { ...runtime, frameId: 0, url: "https://mailsuite.com/en/dashboard/welcome" }
  const gmail = { ...runtime, frameId: 0, url: "https://mail.google.com/mail/u/0/" }
  const login = { loggedIn: true, jwt: "test" }
  await rememberLogin(gmail, "userLoggedIn", "a", login)
  await rememberLogin({ ...dashboard, frameId: 1 }, "userLoggedIn", "a", login)
  assert.equal((await withLogins(gmail, [])).length, 0)
  assert.equal(await rememberLogin(dashboard, "userLoggedIn", "a", login), true)
  assert.equal((await withLogins(dashboard, [])).length, 0)
  assert.equal((await withLogins(gmail, []))[0].jwt, "test")
  await rememberLogin(gmail, "jwtRefreshed", "a", "new")
  assert.equal((await withLogins(gmail, []))[0].jwt, "new")
  assert.deepEqual(await withLogins(gmail, [{ hash: "a" }]), [{ hash: "a" }])
  await rememberLogin(dashboard, "userLoggedIn", "a", { loggedIn: false })
  assert.equal((await withLogins(gmail, [])).length, 0)
})
