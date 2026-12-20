import test from 'node:test';
import assert from 'node:assert/strict';
import config from '../vite.config.js';

test('Vercel builds require an HTTPS API origin without a path', () => {
  // Creates or updates the value declared in `const previousVercel = process.env.BGV_VERCEL;`.
  const previousVercel = process.env.BGV_VERCEL;
  // Creates or updates the value declared in `const previousApiBase = process.env.VITE_API_BASE;`.
  const previousApiBase = process.env.VITE_API_BASE;
  try {
    process.env.BGV_VERCEL = '1';
    delete process.env.VITE_API_BASE;
    // Invokes `assert.throws(() => config({}), /VITE_API_BASE/);` and uses its result or side effect.
    assert.throws(() => config({}), /VITE_API_BASE/);

    // Sends or processes the API operation in `process.env.VITE_API_BASE = 'https://api.example.com/api';`.
    process.env.VITE_API_BASE = 'https://api.example.com/api';
    assert.throws(() => config({}), /VITE_API_BASE/);

    // Sends or processes the API operation in `process.env.VITE_API_BASE = 'https://api.example.com/';`.
    process.env.VITE_API_BASE = 'https://api.example.com/';
    // Invokes `assert.ok(config({}).plugins);` and uses its result or side effect.
    assert.ok(config({}).plugins);
  } finally {
    // Checks `if (previousVercel === undefined) delete process.env.BGV_VERCEL;` and runs the matching branch only.
    if (previousVercel === undefined) delete process.env.BGV_VERCEL;
    else process.env.BGV_VERCEL = previousVercel;
    // Checks `if (previousApiBase === undefined) delete process.env.VITE_API_BASE;` and runs the matching branch only.
    if (previousApiBase === undefined) delete process.env.VITE_API_BASE;
    else process.env.VITE_API_BASE = previousApiBase;
  }
});