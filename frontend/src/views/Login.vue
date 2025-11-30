<template>
  <div class="min-vh-100 d-flex align-items-center justify-content-center bg-light">
    <div class="container">
      <div class="row justify-content-center">
        <div class="col-md-5 col-lg-4">
          <div class="card shadow-sm">
            <div class="card-body p-4">
              <div class="text-center mb-4">
                <img src="@/assets/logo.png" alt="Logo" class="logo-large" />
                <h3 class="mt-3 mb-0 fw-bold">Vehicle Parking System</h3>
                <p class="text-muted">Sign in to continue</p>
              </div>
              
              <form @submit.prevent="submit">
                <div class="mb-3">
                  <label for="username" class="form-label">Username</label>
                  <input 
                    id="username"
                    v-model="username" 
                    type="text" 
                    class="form-control" 
                    required 
                  />
                </div>

                <div class="mb-3">
                  <label for="password" class="form-label">Password</label>
                  <input 
                    id="password"
                    v-model="password" 
                    type="password" 
                    class="form-control" 
                    required 
                  />
                </div>

                <button 
                  type="submit" 
                  class="btn btn-primary w-100"
                  :disabled="loading"
                >
                  {{ loading ? 'Signing in...' : 'Sign In' }}
                </button>

                <div v-if="error" class="alert alert-danger mt-3 mb-0">
                  {{ error }}
                </div>
              </form>

              <hr class="my-4">
              
              <p class="text-center text-muted mb-0">
                Don't have an account? 
                <router-link to="/register">Register</router-link>
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import api from "@/services/api";

export default {
  name: "Login",
  data() {
    return {
      username: "",
      password: "",
      error: "",
      loading: false,
    };
  },
  methods: {
    async submit() {
      this.error = "";
      this.loading = true;
      try {
        const payload = { username: this.username, password: this.password };
        const res = await api.post("/auth/login", payload);

        console.log("login response:", res?.data ?? res);

        const body = res.data || {};
        const token = body.access_token || body.token || (body.data && (body.data.access_token || body.data.token));

        if (token) {
          localStorage.setItem("access_token", token);
        }

        const user = body.user || body.data?.user || null;
        const role = user?.role || body.role || null;

        if (role) {
          localStorage.setItem("user_role", role);
        }

        if (role === "admin") {
          this.$router.push({ name: "AdminDashboard" });
          return;
        } else if (role === "user" || role === "customer") {
          this.$router.push({ name: "UserDashboard" });
          return;
        }

        if (res.status === 200) {
          this.$router.push({ name: "UserDashboard" });
          return;
        }

        throw new Error("Unexpected login response");
      } catch (err) {
        console.error("login error:", err);
        this.error = err.response?.data?.message || err.response?.data?.error || err.message || "Login failed";
      } finally {
        this.loading = false;
      }
    },
  },
};
</script>

<style scoped>
.logo-large { height: 100px; width: auto; object-fit: contain; }
/* Minimal custom styles - Bootstrap does the rest */
</style>