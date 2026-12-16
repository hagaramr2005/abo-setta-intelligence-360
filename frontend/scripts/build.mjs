import { copyFile, mkdir, readdir } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const source = new URL('../src/', import.meta.url);
const output = new URL('../dist/', import.meta.url);
await mkdir(output, { recursive: true });
const files = await readdir(source);
for (const file of files) {
  const input = new URL(file, source);
  if (file.endsWith('.js')) {
    execFileSync(process.execPath, ['--check', fileURLToPath(input)], { stdio: 'inherit' });
  }
  await copyFile(input, new URL(file, output));
}
console.log(`Built ${files.length} assets into frontend/dist.`);
