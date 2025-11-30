import { createRouter, createWebHistory } from "vue-router";
import Login from "@/views/Login.vue";
import Register from "@/views/Register.vue";

/**
 * Route list
 * - AdminDashboard and UserDashboard should exist in src/views
 * - Keep lazy-loaded components for faster initial load
 */
const routes = [
  { path: "/", redirect: "/login" },
  { path: "/login", component: Login, name: "Login" },
  { path: "/register", component: Register, name: "Register" },

  {
    path: "/admin",
    name: "AdminDashboard",
    component: () => import("@/views/AdminDashboard.vue"),
    meta: { requiresAuth: true, role: "admin" }
  },

  {
  path: "/admin/lots/:id/spots",
  name: "AdminLotSpots",
  component: () => import("@/views/AdminLotSpots.vue"),
  meta: { requiresAuth: true, role: "admin" }
},

  {
    path: "/user",
    name: "UserDashboard",
    component: () => import("@/views/UserDashboard.vue"),
    meta: { requiresAuth: true, role: "user" }
  },

  // fallback route (optional)
  { path: "/:catchAll(.*)", redirect: "/" }
];

const router = createRouter({
  history: createWebHistory(),
  routes
});

/**
 * Helper: safe-get cached role
 * You can store user_role on login for fast client-side routing.
 */
function getCachedRole() {
  try {
    return localStorage.getItem("user_role"); // 'admin' or 'user'
  } catch (e) {
    return null;
  }
}

/**
 * Auth guard:
 * - If route requires auth and there's no token -> redirect to login
 * - If user visits /login while token present -> redirect to role dashboard
 * - If route requires a specific role (meta.role) and cached role is different,
 *   load is allowed but can optionally block it and redirect to proper dashboard.
 *
 * NOTE: This guard intentionally keeps server-side validation responsibility on backend.
 *       It prevents casual client-side access but backend must verify role on each API call.
 */
router.beforeEach(async (to, from, next) => {
  const token = localStorage.getItem("access_token");
  const cachedRole = getCachedRole();

  // If trying to access a protected route without a token, go to login
  if (to.meta?.requiresAuth && !token) {
    return next({ name: "Login" });
  }

  // If user hits Login but already logged in, send them to their dashboard
  if (to.name === "Login" && token) {
    if (cachedRole === "admin") return next({ name: "AdminDashboard" });
    if (cachedRole === "user") return next({ name: "UserDashboard" });

    // If role not cached: optionally fetch profile from backend to find role.

    // fallback if not enabled /auth/me check
    return next({ name: "UserDashboard" });
  }

  // If route requires a specific role, can allow or redirect:
  if (to.meta?.role && cachedRole && to.meta.role !== cachedRole) {
    // If an admin tries to open /user might want to allow; adjust policy here.
    // For strict redirect:
    if (cachedRole === "admin") return next({ name: "AdminDashboard" });
    return next({ name: "UserDashboard" });
  }

  // default pass-through
  next();
});

export default router;