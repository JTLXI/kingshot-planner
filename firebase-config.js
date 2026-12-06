// Paste your Firebase web app settings here (Firebase console → Project settings → Your apps → Config).
// These values are meant to be public: security comes from firestore.rules, not from hiding them.
export const firebaseConfig = {
  apiKey: "AIzaSyC6BzVSu65GgUjMCnjcWaBa5DuHzg7ZKj0",
  authDomain: "kingshot-planner-7272e.firebaseapp.com",
  projectId: "kingshot-planner-7272e",
  storageBucket: "kingshot-planner-7272e.firebasestorage.app",
  messagingSenderId: "686925544078",
  appId: "1:686925544078:web:b5b17ac6eaacfc775967df",
};

// The email of the admin account you create in Firebase Authentication.
// Admins only type the password (the "admin key") on the site.
export const ADMIN_EMAIL = "joestin222@gmail.com";

// Each kingdom's admin account (its "admin key" is this account's password). No email is ever sent to it.
// Must match kingdomAdmin() in firestore.rules.
export const kingdomAdminEmail = kid => `kingdom-${kid}@kingshot-planner-7272e.firebaseapp.com`;
