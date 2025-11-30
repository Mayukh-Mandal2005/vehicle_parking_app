<template>
  <div class="min-vh-100 d-flex align-items-center justify-content-center bg-light">
    <div class="container">
      <div class="row justify-content-center">
        <div class="col-md-8 col-lg-6">
          <div class="card shadow-sm">
            <div class="card-body p-4">
              <div class="text-center mb-4">
                <img src="@/assets/logo.png" alt="Logo" class="logo-large" />
                <h3 class="mt-3 mb-0 fw-bold">Vehicle Parking System</h3>
                <p class="text-muted">Create your account</p>
              </div>
              
              <form @submit.prevent="submit">
                <div class="row g-3">
                  <div class="col-md-6">
                    <label for="username" class="form-label">Username</label>
                    <input 
                      id="username"
                      v-model="form.username" 
                      type="text" 
                      class="form-control" 
                      required 
                    />
                  </div>

                  <div class="col-md-6">
                    <label for="email" class="form-label">Email</label>
                    <input 
                      id="email"
                      v-model="form.email" 
                      type="email" 
                      class="form-control" 
                      required 
                    />
                  </div>

                  <div class="col-md-6">
                    <label for="password" class="form-label">Password</label>
                    <input 
                      id="password"
                      v-model="form.password" 
                      type="password" 
                      class="form-control" 
                      required 
                    />
                  </div>

                  <div class="col-md-6">
                    <label for="fullname" class="form-label">Full Name</label>
                    <input 
                      id="fullname"
                      v-model="form.fullname" 
                      type="text" 
                      class="form-control" 
                      required 
                    />
                  </div>

                  <div class="col-md-6">
                    <label for="phone" class="form-label">Phone</label>
                    <input 
                      id="phone"
                      v-model="form.phone" 
                      type="tel" 
                      class="form-control" 
                      required 
                    />
                  </div>

                  <div class="col-md-6">
                    <label for="pincode" class="form-label">Pincode</label>
                    <input 
                      id="pincode"
                      v-model="form.pincode" 
                      type="text" 
                      class="form-control" 
                      required 
                    />
                  </div>

                  <div class="col-12">
                    <label for="address" class="form-label">Address</label>
                    <textarea 
                      id="address"
                      v-model="form.address" 
                      class="form-control" 
                      rows="2"
                      required
                    ></textarea>
                  </div>
                </div>

                <button 
                  type="submit" 
                  class="btn btn-primary w-100 mt-3"
                  :disabled="loading"
                >
                  {{ loading ? 'Creating Account...' : 'Create Account' }}
                </button>

                <div v-if="error" class="alert alert-danger mt-3 mb-0">
                  {{ error }}
                </div>

                <div v-if="success" class="alert alert-success mt-3 mb-0">
                  {{ success }}
                </div>
              </form>

              <hr class="my-4">
              
              <p class="text-center text-muted mb-0">
                Already have an account? 
                <router-link to="/login">Sign in</router-link>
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
  name: "Register",
  data() {
    return {
      form: {
        username: "",
        email: "",
        password: "",
        fullname: "",
        phone: "",
        pincode: "",
        address: ""
      },
      error: "",
      success: "",
      loading: false,
    };
  },
  methods: {
    async submit() {
      this.error = "";
      this.success = "";
      this.loading = true;

      try {
        const res = await api.post("/auth/register", this.form);
        
        console.log("register response:", res?.data ?? res);

        this.success = res.data?.message || "Registration successful! Redirecting to login...";
        
        // Reset form
        this.form = {
          username: "",
          email: "",
          password: "",
          fullname: "",
          phone: "",
          pincode: "",
          address: ""
        };

        // Redirect to login after 2 seconds
        setTimeout(() => {
          this.$router.push({ name: "Login" });
        }, 2000);

      } catch (err) {
        console.error("register error:", err);
        this.error = err.response?.data?.message || err.response?.data?.error || err.message || "Registration failed";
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
