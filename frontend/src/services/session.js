// Creates or updates the value declared in `const TOKEN_KEY = 'bgv_token';`.
const TOKEN_KEY = 'bgv_token';
// Creates or updates the value declared in `const USER_KEY = 'bgv_user';`.
const USER_KEY = 'bgv_user';

// Defines the function or callback in `export function saveSession(user, token) {`.
export function saveSession(user, token) {
  // Reads or writes browser storage for `sessionStorage.setItem(TOKEN_KEY, token);`.
  sessionStorage.setItem(TOKEN_KEY, token);
  // Reads or writes browser storage for `sessionStorage.setItem(USER_KEY, JSON.stringify(user));`.
  sessionStorage.setItem(USER_KEY, JSON.stringify(user));
}

// Defines the function or callback in `export function getSessionUser() {`.
export function getSessionUser() {
  // Creates or updates the value declared in `const user = sessionStorage.getItem(USER_KEY);`.
  const user = sessionStorage.getItem(USER_KEY);
  // Checks `if (!user) return null;` and runs the matching branch only.
  if (!user) return null;
  // Attempts the enclosed operation and routes failures to the catch block.
  try {
    // Returns ` JSON.parse(user)` to the caller.
    return JSON.parse(user);
  } catch {
    clearSession();
    // Returns ` null` to the caller.
    return null;
  }
}

// Defines the function or callback in `export function clearSession() {`.
export function clearSession() {
  // Reads or writes browser storage for `sessionStorage.removeItem(TOKEN_KEY);`.
  sessionStorage.removeItem(TOKEN_KEY);
  // Reads or writes browser storage for `sessionStorage.removeItem(USER_KEY);`.
  sessionStorage.removeItem(USER_KEY);
  // Invokes `window.dispatchEvent(new Event('bgv:logout'));` and uses its result or side effect.
  window.dispatchEvent(new Event('bgv:logout'));
}

// Defines the function or callback in `export function logoutSession() {`.
export function logoutSession() {
  clearSession();
  window.location.hash = '#/login';
}

// Defines the function or callback in `export function routeForRole(role) {`.
export function routeForRole(role) {
  // Checks `if (role === 'PM') return '#/pm-dashboard';` and runs the matching branch only.
  if (role === 'PM') return '#/pm-dashboard';
  // Checks `if (role === 'PMO_ADMIN') return '#/admin';` and runs the matching branch only.
  if (role === 'PMO_ADMIN') return '#/admin';
  // Checks `if (role === 'SUPER_ADMIN') return '#/super-admin';` and runs the matching branch only.
  if (role === 'SUPER_ADMIN') return '#/super-admin';
  // Returns ` ''` to the caller.
  return '';
}