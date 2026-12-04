// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

// Writes THIRD_PARTY_NOTICES.md: every package the production web build ships, with its licence text.
//
//   node scripts/notices.mjs          (npm run notices)
//
// It bundles src/main.tsx the way the real build sees it (no mock mode, every lazy page followed) and
// keeps the node_modules packages that end up in the bundle, so packages that are installed but never
// shipped (dev tools, unused parts of a library) are not listed. Tailwind is listed too: its CSS is
// generated into the bundle rather than imported.
import { build } from 'esbuild'
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const web = fileURLToPath(new URL('..', import.meta.url))
const src = path.join(web, 'src')
const nm = path.join(web, 'node_modules')

const result = await build({
  entryPoints: [path.join(src, 'main.tsx')],
  bundle: true,
  write: false,
  metafile: true,
  outdir: path.join(web, 'node_modules/.cache/notices'),
  format: 'esm',
  splitting: true,
  platform: 'browser',
  logLevel: 'error',
  jsx: 'automatic',
  alias: { '@': src },
  // the real build: no mock mode, so the mock and the dev gallery are not followed
  define: { 'import.meta.env.VITE_TT_ROBOTICS_MOCK': '"0"', 'import.meta.env.DEV': 'false', 'import.meta.env.PROD': 'true' },
  loader: { '.css': 'empty', '.svg': 'empty', '.png': 'empty', '.jpg': 'empty', '.woff2': 'empty', '.woff': 'empty', '.glb': 'empty', '.wav': 'empty', '.mp4': 'empty' },
})

/** The package directory a bundled file belongs to (scoped names, nested node_modules). */
function packageDir(file) {
  const abs = path.resolve(web, file)
  const marker = `${path.sep}node_modules${path.sep}`
  const i = abs.lastIndexOf(marker)
  if (i < 0) return null
  const rest = abs.slice(i + marker.length).split(path.sep)
  const name = rest[0].startsWith('@') ? `${rest[0]}/${rest[1]}` : rest[0]
  return path.join(abs.slice(0, i), 'node_modules', name)
}

const dirs = new Set()
for (const file of Object.keys(result.metafile.inputs)) {
  const dir = packageDir(file)
  if (dir) dirs.add(dir)
}
dirs.add(path.join(nm, 'tailwindcss'))

/** A package's homepage or repository as a URL ("user/repo" and "git+https://….git" included). */
function link(url) {
  if (!url) return null
  if (/^[\w.-]+\/[\w.-]+$/.test(url)) return `https://github.com/${url}`
  if (/^github:/.test(url)) return `https://github.com/${url.slice(7)}`
  return url.replace(/^git\+/, '').replace(/^git:\/\//, 'https://').replace(/^ssh:\/\/git@/, 'https://').replace(/\.git(#.*)?$/, '')
}

/** The MIT licence, for packages that declare it in package.json but ship no licence file. */
const MIT = (holder) => `MIT License

Copyright (c) ${holder}

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and
to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of
the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO
THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF
CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
IN THE SOFTWARE.`

const LICENSE_FILE = /^(licen[sc]e|copying|notice)(\.(md|txt|markdown))?$/i

const packages = [...dirs]
  .map((dir) => {
    const pkg = JSON.parse(readFileSync(path.join(dir, 'package.json'), 'utf8'))
    const files = existsSync(dir) ? readdirSync(dir).filter((f) => LICENSE_FILE.test(f)).sort() : []
    const texts = files.map((f) => ({ file: f, text: readFileSync(path.join(dir, f), 'utf8').trim() }))
    const license = typeof pkg.license === 'string' ? pkg.license : (pkg.license?.type ?? (pkg.licenses ?? []).map((l) => l.type).join(' OR ')) || 'UNKNOWN'
    const repo = typeof pkg.repository === 'string' ? pkg.repository : pkg.repository?.url
    const author = typeof pkg.author === 'string' ? pkg.author.replace(/\s*[<(].*$/, '') : (pkg.author?.name ?? null)
    return { name: pkg.name, version: pkg.version, license, homepage: link(pkg.homepage ?? repo), author, texts }
  })
  // one entry per name and version (a package can be nested twice)
  .filter((p, i, all) => all.findIndex((q) => q.name === p.name && q.version === p.version) === i)
  .sort((a, b) => a.name.localeCompare(b.name))

const byLicense = new Map()
for (const p of packages) byLicense.set(p.license, [...(byLicense.get(p.license) ?? []), p])

const out = []
out.push('# Third-party notices: TT-Robotics web app')
out.push('')
out.push('The web app (`web/`) ships the packages below in its production build. Each keeps its own licence;')
out.push('the full texts follow. Generated by `npm run notices` (`web/scripts/notices.mjs`) from the packages the')
out.push('build bundles; regenerate it when dependencies change.')
out.push('')
out.push('Notes:')
out.push('')
out.push('- **Fonts.** Inter Tight (The Inter Project Authors) and IBM Plex Mono (IBM; Reserved Font Name "Plex")')
out.push('  are bundled unmodified from their fontsource packages under the SIL Open Font License 1.1, whose text')
out.push('  is below. TT-Robotics serves them itself and requests nothing from font services.')
out.push('- **Tenstorrent marks.** Vesper\'s icons include Tenstorrent product logos. The MIT licence covers the code,')
out.push('  not the trademarks.')
out.push('- **Models and footage.** Model and sample-video licences (HaMeR/MANO and VGGT non-commercial, S2 Pro')
out.push('  research licence, Pexels and Pixabay credits) are not web dependencies; the app names them where they')
out.push('  apply (Settings → About, and a credit wherever a sample plays).')
out.push('')
out.push('## Packages')
out.push('')
out.push('| Package | Version | Licence |')
out.push('|---|---|---|')
for (const p of packages) out.push(`| ${p.homepage ? `[${p.name}](${p.homepage})` : p.name} | ${p.version} | ${p.license} |`)
out.push('')
out.push('## Licence texts')
for (const [license, list] of [...byLicense.entries()].sort((a, b) => a[0].localeCompare(b[0]))) {
  out.push('')
  out.push(`### ${license}`)
  for (const p of list) {
    out.push('')
    out.push(`#### ${p.name} ${p.version}`)
    out.push('')
    if (p.texts.length === 0) {
      // no licence file in the package: the standard text for MIT, else the same licence's text above
      if (license === 'MIT') {
        out.push(`The package ships no licence file; its package.json declares MIT${p.author ? `, by ${p.author}` : ''}.`, '', '```text', MIT(p.author ?? `the ${p.name} authors`), '```')
      } else {
        const other = list.find((q) => q.texts.length > 0)
        out.push(`The package ships no licence file; its package.json declares ${license}${other ? `, whose full text is reproduced under ${other.name} in this section` : ''}.`)
      }
      continue
    }
    for (const t of p.texts) {
      if (p.texts.length > 1) out.push(`\`${t.file}\`:`, '')
      out.push('```text')
      out.push(t.text.replace(/```/g, "'''"))
      out.push('```')
    }
  }
}
out.push('')
writeFileSync(path.join(web, 'THIRD_PARTY_NOTICES.md'), out.join('\n'))
console.log(`THIRD_PARTY_NOTICES.md: ${packages.length} packages, ${byLicense.size} licences (${[...byLicense.keys()].join(', ')})`)
