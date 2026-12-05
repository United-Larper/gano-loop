import { randomBytes, timingSafeEqual } from 'node:crypto'
import { readFile, writeFile } from 'node:fs/promises'
import { createServer, createConnection } from 'node:net'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { start } from 'node:repl'
import { pathToFileURL } from 'node:url'

const pipe = '\\\\.\\pipe\\ganoloop-puppeteer'
const discovery = join(tmpdir(), 'ganoloop-puppeteer.json')

async function serve(modulePath) {
  if (!modulePath) throw new Error('Supply the installed puppeteer-core entry point.')
  const token = randomBytes(32)
  let browser
  const server = createServer(socket => {
    let header = Buffer.alloc(0)
    socket.on('error', () => socket.destroy())
    socket.setTimeout(5000, () => socket.destroy())
    socket.on('data', function authenticate(chunk) {
      header = Buffer.concat([header, chunk])
      const newline = header.indexOf(10)
      if (newline < 0 && header.length <= 80) return
      if (newline < 0 || newline > 80) return socket.destroy()
      const [mode, hex] = header.subarray(0, newline).toString().split(' ')
      const supplied = Buffer.from(hex ?? '', 'hex')
      if (supplied.length !== token.length || !timingSafeEqual(supplied, token)) return socket.destroy()
      if (mode === 'status') return socket.end(JSON.stringify({ pid: process.pid, connected: browser?.connected === true }) + '\n')
      if (mode !== 'repl' || !browser?.connected) return socket.end('Chrome connection is unavailable.\n')
      socket.pause()
      socket.off('data', authenticate)
      socket.setTimeout(0)
      socket.unshift(header.subarray(newline + 1))
      const shell = start({ prompt: 'ganoloop> ', input: socket, output: socket, terminal: false })
      Object.defineProperty(shell.context, 'browser', { value: browser, enumerable: true })
      shell.on('exit', () => socket.end())
      socket.resume()
    })
  })
  await new Promise((resolve, reject) => {
    server.once('error', reject)
    server.listen(pipe, resolve)
  })
  try {
    const { default: puppeteer } = await import(pathToFileURL(modulePath).href)
    browser = await puppeteer.connect({ channel: 'chrome', defaultViewport: null, protocolTimeout: 30000 })
    await writeFile(discovery, JSON.stringify({ token: token.toString('hex') }))
    console.log('GanoLoop browser REPL connected.')
    browser.on('disconnected', () => console.error('Chrome disconnected. Restart the service to connect again.'))
  } catch (error) {
    server.close()
    await browser?.disconnect()
    throw error
  }
}

async function connect(mode) {
  let config
  try {
    config = JSON.parse(await readFile(discovery, 'utf8'))
  } catch (error) {
    if (error.code !== 'ENOENT') throw error
    console.error('The GanoLoop browser REPL has not connected to Chrome yet.')
    process.exitCode = 1
    return
  }
  const { token } = config
  const socket = createConnection(pipe)
  socket.on('error', error => {
    console.error(error.message)
    process.exitCode = 1
    process.stdin.pause()
  })
  socket.on('connect', () => {
    socket.write(`${mode} ${token}\n`)
    if (mode === 'repl') {
      process.stdin.pipe(socket, { end: false })
      process.stdin.on('end', () => socket.write('\n.exit\n'))
    }
  })
  socket.pipe(process.stdout, { end: false })
  socket.on('end', () => process.stdin.pause())
}

const [mode = 'status', modulePath] = process.argv.slice(2)
if (mode === 'serve') await serve(modulePath)
else if (mode === 'status' || mode === 'repl') await connect(mode)
else throw new Error('Expected serve, status, or repl.')
