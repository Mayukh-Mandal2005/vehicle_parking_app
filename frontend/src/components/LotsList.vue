<template>
  <div>
    <div v-if="loading">Loading lots…</div>
    <div v-if="error" style="color:crimson">{{ error }}</div>
    <ul v-if="lots && lots.length">
      <li v-for="lot in lots" :key="lot.id" style="margin:10px 0;padding:12px;border-radius:8px;background:white">
        <div style="display:flex;justify-content:space-between;align-items:center">
          <div>
            <strong>{{ lot.name || lot.title || 'Lot #' + lot.id }}</strong>
            <div style="font-size:13px;color:var(--muted)">capacity: {{ lot.capacity ?? lot.size ?? '—' }} — occupied: {{ lot.occupied ?? lot.current ?? 0 }}</div>
          </div>
          <div style="text-align:right">
            <div style="font-size:12px;color:var(--muted)">{{ formatStatus(lot) }}</div>
            <button @click="$emit('view', lot)" style="margin-top:6px;padding:6px 8px">View</button>
          </div>
        </div>
      </li>
    </ul>
    <div v-else-if="!loading">No lots found.</div>
  </div>
</template>

<script>
export default {
  name: "LotsList",
  props: {
    fetchUrl: { type: String, default: "/lots" }
  },
  data() {
    return { lots: [], loading: false, error: "" };
  },
  emits: ["view"],
  mounted() {
    this.load();
  },
  methods: {
    async load() {
      this.loading = true; this.error = "";
      try {
        // parent can override fetchUrl and handle actual request; default expects parent to pass data via prop
        // But we also allow parent to fetch via $emit or pass list via prop.
        this.$emit("fetch-start");
      } catch (err) {
        this.error = err.message || "Failed to load lots";
      } finally {
        this.loading = false;
      }
    },
    formatStatus(l) {
      const cap = l.capacity ?? l.size ?? null;
      const occ = l.occupied ?? l.current ?? 0;
      if (cap) return `${Math.round((occ / cap) * 100)}% full`;
      return `${occ} occupied`;
    }
  }
};
</script>