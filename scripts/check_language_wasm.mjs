// Exercise only a just-built, trusted producer module. The pinned Kit separately
// verifies host limits and ABI conformance for both package representations.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const [, , language, file] = process.argv;
const fixtures = JSON.parse(readFileSync(new URL('language_fixtures.json', import.meta.url), 'utf8'));
assert.ok(Object.hasOwn(fixtures, language) && fixtures[language].length > 0);
const module = new WebAssembly.Module(readFileSync(file));
assert.deepEqual(WebAssembly.Module.imports(module), []);
const decoder = new TextDecoder('utf-8', { fatal: true });

function run(request) {
    const { memory, talos_language_abi_version: version, talos_language_alloc: allocate,
        talos_language_run: execute } = new WebAssembly.Instance(module).exports;
    assert.equal(version(), 2);
    const input = Buffer.from(JSON.stringify(request));
    const pointer = allocate(input.length);
    assert.ok(pointer > 0);
    new Uint8Array(memory.buffer, pointer, input.length).set(input);
    const packed = execute(pointer, input.length);
    const start = Number(packed >> 32n);
    const size = Number(packed & 0xffffffffn);
    assert.ok(start > 0 && size > 0 && size <= 256 * 1024);
    const result = decoder.decode(new Uint8Array(memory.buffer, start, size));
    assert.equal(execute(pointer, input.length), 0n, 'one request per instance');
    return JSON.parse(result);
}

for (const fixture of fixtures[language]) {
    const { source, tokens } = fixture;
    const bytes = Buffer.from(source);
    assert.ok(tokens.length > 0);
    assert.deepEqual(run({ language, source }), { Spans: tokens.map(([a, b, tag]) => [a, b, tag]) });
    let end = 0;
    for (const [a, b, , text] of tokens) {
        assert.ok(end <= a && a < b && b <= bytes.length);
        assert.equal(decoder.decode(bytes.subarray(a, b)), text);
        end = b;
    }
    for (const operation of ['list_symbols', 'find_symbol', 'find_references', 'list_imports']) {
        const query = operation.startsWith('find_') ? { operation, name: 'sample' } : { operation };
        const response = run({ language, source, abi_version: 1, operation: query });
        assert.deepEqual(response, { Result: fixture[operation] }, language + ' ' + operation);
    }
}

const unavailable = { Unavailable: 'unsupported language or oversized source' };
for (const other of [...Object.keys(fixtures), 'rust', 'python', 'jsdoc', 'yaml']) {
    if (other === language) continue;
    const request = { language: other, source: '42' };
    assert.deepEqual(run(request), unavailable);
    assert.deepEqual(run({ ...request, abi_version: 1, operation: { operation: 'list_symbols' } }),
        unavailable);
}
assert.deepEqual(run({ language, source: ' '.repeat(256 * 1024 + 1) }),
    unavailable);
assert.deepEqual(run({ language, source: '42', abi_version: 2, operation: { operation: 'list_symbols' } }),
    { Unavailable: 'unsupported symbol protocol' });
