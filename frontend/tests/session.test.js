import { afterEach, test } from 'node:test';
import assert from 'node:assert/strict';
import { clearSession, getSessionUser, routeForRole, saveSession } from '../src/services/session.js';

// Creates or updates the value declared in `const storage = new Map();`.
const storage = new Map();
// Reads or writes browser storage for `globalThis.sessionStorage = {`.
globalThis.sessionStorage = {
  // Defines the function or callback in `getItem: (key) => storage.get(key) ?? null,`.
  getItem: (key) => storage.get(key) ?? null,
  // Defines the function or callback in `setItem: (key, value) => storage.set(key, String(value)),`.
  setItem: (key, value) => storage.set(key, String(value)),
  // Defines the function or callback in `removeItem: (key) => storage.delete(key),`.
  removeItem: (key) => storage.delete(key),
};
// Defines the function or callback in `globalThis.window = { dispatchEvent: () => {} };`.
globalThis.window = { dispatchEvent: () => {} };

afterEach(() => {
  // Invokes `storage.clear();` and uses its result or side effect.
  storage.clear();
});

test('session persists only the returned account and its token', () => {
  // Creates or updates the value declared in `const user = { userId: 'u-1', role: 'PM', psNumber: '00123' };`.
  const user = { userId: 'u-1', role: 'PM', psNumber: '00123' };
  saveSession(user, 'jwt');
  // Invokes `assert.deepEqual(getSessionUser(), user);` and uses its result or side effect.
  assert.deepEqual(getSessionUser(), user);
  // Invokes `assert.equal(storage.get('bgv_token'), 'jwt');` and uses its result or side effect.
  assert.equal(storage.get('bgv_token'), 'jwt');
});

test('clearing a session removes both identity and token', () => {
  saveSession({ userId: 'u-1' }, 'jwt');
  clearSession();
  // Invokes `assert.equal(getSessionUser(), null);` and uses its result or side effect.
  assert.equal(getSessionUser(), null);
  // Invokes `assert.equal(storage.has('bgv_token'), false);` and uses its result or side effect.
  assert.equal(storage.has('bgv_token'), false);
});

test('each supported role has its own landing route', () => {
  // Invokes `assert.equal(routeForRole('PM'), '#/pm-dashboard');` and uses its result or side effect.
  assert.equal(routeForRole('PM'), '#/pm-dashboard');
  // Invokes `assert.equal(routeForRole('PMO_ADMIN'), '#/admin');` and uses its result or side effect.
  assert.equal(routeForRole('PMO_ADMIN'), '#/admin');
  // Invokes `assert.equal(routeForRole('SUPER_ADMIN'), '#/super-admin');` and uses its result or side effect.
  assert.equal(routeForRole('SUPER_ADMIN'), '#/super-admin');
  // Invokes `assert.equal(routeForRole('UNKNOWN'), '');` and uses its result or side effect.
  assert.equal(routeForRole('UNKNOWN'), '');
});