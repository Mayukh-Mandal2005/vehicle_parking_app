<template>
  <div class="container">
    <header style="display:flex;justify-content:space-between;align-items:center">
      <div>
        <h2>Parking Spots — Lot {{ lotId }}</h2>
        <p v-if="lotInfo" class="muted">Location: {{ lotInfo.location }} — {{ lotInfo.address }}</p>
      </div>
      <div>
        <button @click="$router.push({ name: 'AdminDashboard' })">Back to Lots</button>
      </div>
    </header>

    <section style="margin-top:16px">
      <div v-if="loading" class="muted">Loading spots…</div>
      <div v-if="error" class="error">{{ error }}</div>

      <div v-if="!loading && spots.length">
        <table style="width:100%; border-collapse:collapse">
          <thead>
            <tr style="text-align:left">
              <th style="padding:8px">Spot ID</th>
              <th style="padding:8px">Spot Number</th>
              <th style="padding:8px">Status</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="s in spots" :key="s.id" style="border-top:1px solid #eee">
              <td style="padding:8px">{{ s.id }}</td>
              <td style="padding:8px">{{ s.spot_number }}</td>
              <td style="padding:8px">
                <span :class="statusClass(s.status)">{{ statusText(s.status) }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-else-if="!loading" class="muted">No spots found.</div>
    </section>
  </div>
</template>

<script>
import api from "@/services/api";

export default {
  name: "AdminLotSpots",
  data() {
    return {
      lotId: null,
      spots: [],
      loading: false,
      error: "",
      lotInfo: null,
    };
  },
  async created() {
    this.lotId = this.$route.params.id;
    await this.loadSpots();
  },
  methods: {
    statusText(code) {
      if (!code) return "Unknown";
      if (code === "O") return "Occupied";
      if (code === "R") return "Reserved";
      // DB uses "A" for available — treat anything else as Available
      return "Available";
    },
    statusClass(code) {
      if (code === "O") return "status-occupied";
      if (code === "R") return "status-reserved";
      return "status-available";
    },

    async loadSpots() {
      this.loading = true;
      this.error = "";
      try {
        const res = await api.get(`/admin/lots/${this.lotId}/spots`);
        console.log("admin spots response:", res.data);

        // expected shape: { lot: {...}, spots: [...] }
        this.lotInfo = res.data.lot || null;
        this.spots = Array.isArray(res.data.spots) ? res.data.spots : [];
      } catch (err) {
        console.error("Error loading spots:", err);
        this.error = err.response?.data?.message || err.message || "Failed to load spots";
      } finally {
        this.loading = false;
      }
    }
  }
};
</script>

<style scoped>
.muted { color: #6b7280; }
.error { color: crimson; }
table th, table td { padding: 6px 8px; }

/* small status badges */
.status-occupied {
  color: #fff;
  background: #ef4444;
  padding: 4px 8px;
  border-radius: 6px;
  font-weight: 600;
}
.status-reserved {
  color: #fff;
  background: #f59e0b;
  padding: 4px 8px;
  border-radius: 6px;
  font-weight: 600;
}
.status-available {
  color: #065f46;
  background: #dcfce7;
  padding: 4px 8px;
  border-radius: 6px;
  font-weight: 600;
}
</style>
