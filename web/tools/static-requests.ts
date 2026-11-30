/**
 * Build-time request enumerator for the static (GitHub Pages) catalogue.
 *
 * Run with the working directory set to web/ (npm exec keeps the caller's
 * working directory, and this path is relative to web/):
 *
 *   cd web && npm exec --no -- vite-node tools/static-requests.ts -- <abs data dir>
 *
 * Accepts the exporter's data directory or the four input paths in order:
 * spec.json, catalog-orbitals.json, catalog-superpositions.json, catalog-one-d.json.
 * Writes requests.json next to spec.json.
 */
import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

import { buildStaticRequestsFile } from '../src/api/staticEnumeration'

const inputs = process.argv.slice(2)
if ((inputs.length !== 1 && inputs.length !== 6) || inputs.some((input) => input === '')) {
  console.error(
    '用法：static-requests.ts <data 目录> 或 <spec.json> <轨道目录> <叠加态目录> <一维目录> <径向目录> <二维目录>',
  )
  process.exit(2)
}

const names = [
  'spec.json',
  'catalog-orbitals.json',
  'catalog-superpositions.json',
  'catalog-one-d.json',
  'catalog-radial.json',
  'catalog-two-d.json',
]
const paths = inputs.length === 1 ? names.map((name) => resolve(inputs[0], name)) : inputs
const [spec, orbitals, superpositions, experiments, radial, twoD] = paths.map((path): unknown =>
  JSON.parse(readFileSync(path, 'utf-8')),
)
const file = buildStaticRequestsFile(spec, orbitals, superpositions, experiments, radial, twoD)
const target = resolve(dirname(paths[0]), 'requests.json')
writeFileSync(target, `${JSON.stringify(file, null, 2)}\n`, 'utf-8')
console.log(`static-requests: 写出 ${file.requests.length} 个请求 -> ${target}`)
