<template>
  <div class="page bg-light min-vh-100">
    <header class="py-4 bg-white border-bottom">
      <div class="container d-flex align-items-center justify-content-between">
        <div class="d-flex align-items-center gap-3">
          <img src="@/assets/logo.png" alt="Logo" class="logo" />
          <div>
            <h4 class="mb-0 fw-bold">Vehicle Parking System</h4>
            <small class="text-muted">Admin Dashboard</small>
          </div>
        </div>
        <div style="width: 80px;"></div>
      </div>
    </header>

    <div class="container my-4">
      <div class="inner-rect p-4 d-flex flex-column">
        <!-- NAV -->
        <div class="nav-full d-flex align-items-center mb-3">
          <div class="nav-left d-flex align-items-center">
            <div class="badge bg-success text-white">Welcome to Admin</div>
          </div>
          <div class="nav-center flex-grow-1 d-flex justify-content-center">
            <div class="nav-rect px-3 py-1 d-flex align-items-center">
              <ul class="nav mb-0">
                <li class="nav-item"><a class="nav-link px-3 py-1" :class="{ active: activeTab==='home' }" @click="goHome">Home</a></li>
                <li class="nav-item"><a class="nav-link px-3 py-1" :class="{ active: activeTab==='users' }" @click="goUsers">Users</a></li>
                <li class="nav-item"><a class="nav-link px-3 py-1" :class="{ active: activeTab==='reservations' }" @click="goReservations">Reservations</a></li>
                <li class="nav-item"><a class="nav-link px-3 py-1" :class="{ active: activeTab==='summary' }" @click="goSummary">Summary</a></li>
              </ul>
            </div>
          </div>

          <!-- top-right: type dropdown + search input + button + logout -->
          <div class="nav-right d-flex align-items-center gap-2">
            <select v-model="searchType" class="form-select form-select-sm" style="width:110px">
              <option value="all">All</option>
              <option value="lots">Lots</option>
              <option value="spots">Spots</option>
              <option value="users">Users</option>
            </select>

            <input v-model="searchQuery" class="form-control form-control-sm" style="width:220px" placeholder="Search">
            <button class="btn btn-outline-dark btn-sm" @click="doSearch">🔍</button>
            <button class="btn btn-danger btn-sm ms-2" @click="logout">Logout</button>
          </div>
        </div>

        <div class="flex-grow-1">
          <!-- HOME: lots -->
          <div v-if="activeTab==='home'">
            <div class="text-center my-3"><div class="title-pill px-4 py-2">Parking Lots</div></div>

            <div v-if="loading" class="text-muted text-center py-3">Loading lots…</div>
            <div v-if="error" class="text-danger text-center py-2">{{ error }}</div>

            <div v-if="!loading && !lots.length" class="text-center py-5">
              <p class="h5 text-muted">No parking lots found.</p>
              <button class="btn btn-primary btn-lg mt-3" @click="openAdd">+ Add Lot</button>
            </div>

            <div v-if="lots.length" class="row g-3 justify-content-center">
              <div v-for="lot in lots" :key="lot.id" class="col-12 col-sm-6 col-md-4 col-lg-3 d-flex">
                <div class="card w-100 shadow-sm">
                  <div class="card-body d-flex flex-column">
                    <h5 class="card-title">{{ lot.location || 'Untitled' }}</h5>
                    <p class="card-text text-muted mb-1 small">{{ lot.address }} — {{ lot.pincode }}</p>
                    <div class="mb-2 fw-bold">₹ {{ lot.price_per_hour }} / hour</div>

                    <div class="d-flex gap-2 small text-secondary mb-3 flex-wrap">
                      <div>Total: <span class="fw-semibold text-dark">{{ lot.total_spots }}</span></div>
                      <div>Occupied: <span class="fw-semibold text-dark">{{ lot.occupied_spots }}</span></div>
                      <div>Free: <span class="fw-semibold text-dark">{{ lot.total_spots - lot.occupied_spots - (reservedCounts[lot.id]||0) }}</span></div>
                      <div>Reserved: <span class="fw-semibold text-dark">{{ reservedCounts[lot.id] ?? '—' }}</span></div>
                    </div>

                    <div class="mt-auto d-flex gap-2">
                      <button class="btn btn-outline-success btn-sm" @click="openEdit(lot)">Edit</button>
                      <button class="btn btn-info btn-sm text-white" @click="viewSpots(lot)">View Spots</button>
                      <button class="btn btn-outline-danger btn-sm" @click="confirmDeleteLot(lot)">Delete</button>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <!-- Add button centered at bottom of home -->
            <div class="text-center mt-4">
              <button class="btn btn-primary" @click="openAdd">+ Add Lot</button>
            </div>
          </div>

          <!-- USERS: table -->
          <div v-if="activeTab==='users'">
            <h3 class="h5 mb-3 text-center">Registered Users</h3>

            <div v-if="loadingUsers" class="text-center text-muted">Loading users…</div>
            <div v-if="usersError" class="text-danger text-center">{{ usersError }}</div>

            <div v-if="!loadingUsers && users.length === 0" class="text-center py-4 text-muted">
              No registered users found.
            </div>

            <div v-if="users.length" class="table-responsive">
              <table class="table table-bordered table-striped small">
                <thead class="table-light">
                  <tr>
                    <th>ID</th><th>Username</th><th>Email</th><th>Full Name</th><th>Pincode</th><th>Address</th><th>Phone</th><th>Reservations</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="u in users" :key="u.id">
                    <td>{{ u.id }}</td>
                    <td>{{ u.username || '-' }}</td>
                    <td>{{ u.email || '-' }}</td>
                    <td>{{ u.full_name || u.fullname || '-' }}</td>
                    <td>{{ u.pincode || '-' }}</td>
                    <td>{{ u.address || '-' }}</td>
                    <td>{{ u.phone || '-' }}</td>
                    <td>{{ u.reservation_count ?? u.total_reservations ?? 0 }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- RESERVATIONS: table -->
          <div v-if="activeTab==='reservations'">
            <h3 class="h5 mb-3 text-center">All Reservations</h3>

            <div v-if="loadingReservations" class="text-center text-muted">Loading reservations…</div>
            <div v-if="reservationsError" class="text-danger text-center">{{ reservationsError }}</div>

            <div v-if="!loadingReservations && reservations.length === 0" class="text-center py-4 text-muted">
              No reservations found.
            </div>

            <div v-if="reservations.length" class="table-responsive">
              <table class="table table-bordered table-striped small">
                <thead class="table-light">
                  <tr>
                    <th>ID</th><th>User</th><th>Location</th><th>Spot</th><th>Vehicle</th><th>Start Time</th><th>End Time</th><th>Duration</th><th>Price</th><th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="r in reservations" :key="r.reservation_id">
                    <td>{{ r.reservation_id }}</td>
                    <td>{{ r.user ? r.user.username : '-' }}</td>
                    <td>{{ r.lot ? r.lot.location : '-' }}</td>
                    <td>{{ r.spot ? r.spot.spot_number : '-' }}</td>
                    <td>{{ r.vehicle_type || '-' }}</td>
                    <td>{{ formatDateTime(r.start_time) }}</td>
                    <td>{{ formatDateTime(r.end_time) }}</td>
                    <td>{{ r.duration ? `${r.duration.hours}h ${r.duration.minutes}m` : '-' }}</td>
                    <td>{{ r.total_price ? `₹${r.total_price}` : '-' }}</td>
                    <td>
                      <span v-if="r.status === 'Reserved'" class="badge bg-warning">Reserved</span>
                      <span v-else-if="r.status === 'Cancelled'" class="badge bg-secondary">Cancelled</span>
                      <span v-else-if="r.status === 'Active'" class="badge bg-primary">Active</span>
                      <span v-else-if="r.status === 'Completed'" class="badge bg-success">Completed</span>
                      <span v-else class="badge bg-secondary">{{ r.status }}</span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- SEARCH: triggered by top-right bar -->
          <div v-if="activeTab==='search'">
            <h3 class="h5 mb-3 text-center">Search Results</h3>

            <div v-if="searchLoading" class="text-center text-muted">Searching…</div>
            <div v-if="searchError" class="text-danger text-center">{{ searchError }}</div>

            <div v-if="!searchLoading && !searchResultsLots.length && !searchResultsSpots.length && !searchResultsUsers.length" class="text-center text-muted">
              No results
            </div>

            <div v-if="searchResultsLots.length" class="mb-3">
              <h6>Lots</h6>
              <div class="table-responsive">
                <table class="table table-sm table-bordered small">
                  <thead><tr><th>ID</th><th>Location</th><th>Pincode</th><th>Spots</th></tr></thead>
                  <tbody><tr v-for="l in searchResultsLots" :key="l.id">
                    <td>{{ l.id }}</td><td>{{ l.location }}</td><td>{{ l.pincode }}</td><td>{{ l.total_spots }}</td>
                  </tr></tbody>
                </table>
              </div>
            </div>

            <div v-if="searchResultsSpots.length" class="mb-3">
              <h6>Spots</h6>
              <div class="table-responsive">
                <table class="table table-sm table-bordered small">
                  <thead><tr><th>ID</th><th>Lot ID</th><th>Spot #</th><th>Status</th></tr></thead>
                  <tbody><tr v-for="s in searchResultsSpots" :key="s.id">
                    <td>{{ s.id }}</td><td>{{ s.lot_id || s.lot?.id || '-' }}</td><td>{{ s.spot_number }}</td><td>{{ s.status }}</td>
                  </tr></tbody>
                </table>
              </div>
            </div>

            <div v-if="searchResultsUsers.length" class="mb-3">
              <h6>Users</h6>
              <div class="table-responsive">
                <table class="table table-sm table-bordered small">
                  <thead><tr><th>ID</th><th>Username</th><th>Email</th></tr></thead>
                  <tbody><tr v-for="u in searchResultsUsers" :key="u.id">
                    <td>{{ u.id }}</td><td>{{ u.username }}</td><td>{{ u.email }}</td>
                  </tr></tbody>
                </table>
              </div>
            </div>
          </div>

          <!-- SUMMARY: analytics with charts -->
          <div v-if="activeTab==='summary'">
            <div class="text-center my-3"><div class="title-pill px-4 py-2">Analytics Summary</div></div>

            <!-- Admin Job Triggers -->
            <div class="d-flex gap-2 mb-3 justify-content-center">
              <button class="btn btn-warning btn-sm" @click="triggerDailyReminders" :disabled="sendingReminders">
                {{ sendingReminders ? 'Sending...' : '📧 Send Daily Reminders' }}
              </button>
              <button class="btn btn-info btn-sm text-white" @click="triggerMonthlyReport" :disabled="generatingReport">
                {{ generatingReport ? 'Generating...' : '📊 Generate Monthly Reports' }}
              </button>
            </div>

            <div class="analytics-top d-flex gap-3 mb-3 flex-wrap">
              <div class="stat-card p-3">
                <div class="stat-title">Total revenue</div>
                <div class="stat-value">{{ formatMoney(analyticsOverallRevenue) }}</div>
              </div>
              <div class="stat-card p-3">
                <div class="stat-title">Total occupied</div>
                <div class="stat-value">{{ analyticsTotalOccupied }}</div>
              </div>
              <div class="stat-card p-3">
                <div class="stat-title">Today's reservations</div>
                <div class="stat-value">{{ analyticsTotalToday }}</div>
              </div>
            </div>

            <div class="grid-analytics">
              <div class="card-analytics">
                <h6>Occupancy (occupied vs available)</h6>
                <canvas ref="occupancyChart"></canvas>
              </div>

              <div class="card-analytics">
                <h6>Today's reservations by lot</h6>
                <canvas ref="todayChart"></canvas>
              </div>

              <div class="card-analytics wide-analytics">
                <h6>Revenue share</h6>
                <div class="rev-row">
                  <canvas ref="revenueDoughnut" class="dough"></canvas>
                  <div class="rev-side">
                    <canvas ref="revenueBar"></canvas>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Add / Edit modals -->
    <div v-if="showAdd" class="modal-backdrop" @click.self="closeAdd">
      <div class="modal-card">
        <div class="modal-header"><h5 class="modal-title">New Parking Lot</h5><button class="btn-close" @click="closeAdd"></button></div>
        <div class="modal-body">
          <div class="mb-2"><label class="form-label">Location</label><input v-model="form.location" class="form-control" /></div>
          <div class="mb-2"><label class="form-label">Address</label><textarea v-model="form.address" class="form-control" rows="2"></textarea></div>
          <div class="row g-2"><div class="col-6"><label class="form-label">Pincode</label><input v-model="form.pincode" class="form-control" /></div>
            <div class="col-6"><label class="form-label">Price / hour</label><input v-model.number="form.price_per_hour" type="number" class="form-control" /></div>
          </div>
          <div class="mt-2"><label class="form-label">Total spots</label><input v-model.number="form.total_spots" type="number" class="form-control" /></div>
          <div v-if="formError" class="text-danger mt-2">{{ formError }}</div>
        </div>
        <div class="modal-footer"><button class="btn btn-secondary" @click="closeAdd">Cancel</button>
          <button class="btn btn-primary" :disabled="adding" @click="submitAdd">{{ adding ? 'Adding…' : 'Add Lot' }}</button>
        </div>
      </div>
    </div>

    <div v-if="showEdit" class="modal-backdrop" @click.self="closeEdit">
      <div class="modal-card">
        <div class="modal-header"><h5 class="modal-title">Edit Parking Lot</h5><button class="btn-close" @click="closeEdit"></button></div>
        <div class="modal-body">
          <div class="mb-2"><label class="form-label">Location</label><input v-model="editForm.location" class="form-control" /></div>
          <div class="mb-2"><label class="form-label">Address</label><textarea v-model="editForm.address" class="form-control" rows="2"></textarea></div>
          <div class="row g-2">
            <div class="col-6"><label class="form-label">Pincode</label><input v-model="editForm.pincode" class="form-control" /></div>
            <div class="col-6"><label class="form-label">Price / hour</label><input v-model.number="editForm.price_per_hour" type="number" class="form-control" /></div>
          </div>
          <div class="mt-2"><label class="form-label">Total spots</label><input v-model.number="editForm.total_spots" type="number" class="form-control" /></div>
          <div v-if="editError" class="text-danger mt-2">{{ editError }}</div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="closeEdit">Cancel</button>
          <button class="btn btn-primary" :disabled="editing" @click="submitEdit">{{ editing ? 'Saving…' : 'Save Changes' }}</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import api from "@/services/api";
import { Chart, registerables } from "chart.js";
Chart.register(...registerables);

export default {
  name: "AdminDashboard",
  data(){ return {
    activeTab:'home',
    lots:[], loading:false, error:'', reservedCounts:{},

    showAdd:false, adding:false, formError:'', form:{ location:'', address:'', pincode:'', price_per_hour:null, total_spots:null },
    showEdit:false, editing:false, editError:'', editForm:{ id:null, location:'', address:'', pincode:'', price_per_hour:null, total_spots:null },

    users:[], loadingUsers:false, usersError:'',
    reservations:[], loadingReservations:false, reservationsError:'',

    /* search */
    searchQuery:'', searchType:'all',
    searchLoading:false, searchError:'',
    searchResultsLots:[], searchResultsSpots:[], searchResultsUsers:[],

    /* analytics */
    analyticsParking: [],
    analyticsRevenue: {},
    analyticsOverallRevenue: 0,
    analyticsTotalOccupied: 0,
    analyticsTotalToday: 0,
    occupancyChartInst: null,
    todayChartInst: null,
    revenueDoughInst: null,
    revenueBarInst: null,

    /* job triggers */
    sendingReminders: false,
    generatingReport: false
  }},
  async mounted(){ await this.loadLots() },
  methods:{
    goHome(){ this.activeTab='home' },
    async goUsers(){ this.activeTab='users'; await this.loadUsers() },
    async goReservations(){ this.activeTab='reservations'; await this.loadReservations() },
    async goSummary(){ this.activeTab='summary'; await this.fetchAnalytics() },

    /* lots */
    async loadLots(){ this.loading=true; this.error=''; try{ const res=await api.get('/admin/lots'); const d=res.data; this.lots=Array.isArray(d)?d:(d.lots||d); await Promise.all(this.lots.map(l=>this.fetchReserved(l.id))); }catch(e){ this.error=e.response?.data?.message||e.message||'Failed to load lots' }finally{ this.loading=false } },
    async fetchReserved(lotId){ try{ const r=await api.get(`/admin/lots/${lotId}/spots`); const spots=Array.isArray(r.data.spots)?r.data.spots:[]; const reserved=spots.filter(s=>s.status==='R').length; this.$set?this.$set(this.reservedCounts,lotId,reserved):(this.reservedCounts[lotId]=reserved); }catch(e){ this.$set?this.$set(this.reservedCounts,lotId,0):(this.reservedCounts[lotId]=0) } },

    viewSpots(lot){ this.$router.push({ name:'AdminLotSpots', params:{ id:lot.id }}) },

    openAdd(){ this.resetForm(); this.showAdd=true }, closeAdd(){ if(!this.adding) this.showAdd=false }, resetForm(){ this.form={ location:'', address:'', pincode:'', price_per_hour:null, total_spots:null }; this.formError='' },

    async submitAdd(){ this.formError=''; if(!this.form.location||!this.form.address||!this.form.pincode||!this.form.price_per_hour||!this.form.total_spots){ this.formError='All fields required.'; return } if(this.form.total_spots<=0){ this.formError='Total spots must be > 0.'; return } this.adding=true; try{ await api.post('/admin/lots', { ...this.form }); this.showAdd=false; await this.loadLots(); alert('Lot added.') }catch(e){ this.formError=e.response?.data?.message||e.message||'Add failed' }finally{ this.adding=false } },

    openEdit(lot){ this.editForm={ id:lot.id, location:lot.location||'', address:lot.address||'', pincode:lot.pincode||'', price_per_hour:lot.price_per_hour||0, total_spots:lot.total_spots||0 }; this.editError=''; this.showEdit=true }, closeEdit(){ if(!this.editing) this.showEdit=false },

    async submitEdit(){ this.editError=''; const f=this.editForm; if(f.location===''||f.address===''||f.pincode===''||f.price_per_hour===null||f.total_spots===null){ this.editError='All fields required.'; return } if(Number(f.total_spots)<=0){ this.editError='Total spots must be > 0.'; return } this.editing=true; try{ await api.put(`/admin/lots/${f.id}`, { location:f.location, address:f.address, pincode:f.pincode, price_per_hour:f.price_per_hour, total_spots:f.total_spots }); this.showEdit=false; this.editing=false; await this.loadLots(); alert('Lot updated.') }catch(e){ this.editError=e.response?.data?.message||e.message||'Save failed'; this.editing=false; } },

    async confirmDeleteLot(lot){ if(!confirm(`Delete lot "${lot.location}"? Only if ALL spots are available.`)) return; try{ const r=await api.get(`/admin/lots/${lot.id}/spots`); const spots=Array.isArray(r.data.spots)?r.data.spots:[]; if(spots.some(s=>s.status==='O'||s.status==='R')){ alert('Cannot delete: some spots Reserved/Occupied.'); return } }catch(e){ alert('Could not verify spots. Aborting.'); return } try{ await api.delete(`/admin/lots/${lot.id}`) }catch(e){ try{ await api.post(`/admin/lots/delete/${lot.id}`) }catch(er){ alert('Delete failed'); return } } alert('Lot deleted.'); await this.loadLots(); },

    /* users */
    async loadUsers(){ this.loadingUsers=true; this.usersError=''; this.users=[]; try{ const r = await api.get('/admin/users'); const d = r.data; this.users = Array.isArray(d.users) ? d.users : (Array.isArray(d) ? d : []); }catch(e){ const status = e.response?.status; const msg = e.response?.data?.message || e.response?.data || e.message || 'Failed to load users'; this.usersError = status ? `Request failed with status code ${status}` : msg; console.error('loadUsers error:', e); }finally{ this.loadingUsers=false } },

    /* reservations */
    async loadReservations(){ this.loadingReservations=true; this.reservationsError=''; this.reservations=[]; try{ const r = await api.get('/admin/reservations'); const d = r.data; this.reservations = Array.isArray(d) ? d : []; }catch(e){ const status = e.response?.status; const msg = e.response?.data?.message || e.response?.data || e.message || 'Failed to load reservations'; this.reservationsError = status ? `Request failed with status code ${status}` : msg; console.error('loadReservations error:', e); }finally{ this.loadingReservations=false } },

    /* SEARCH: uses dropdown to decide which endpoints/params to call */
    async doSearch(){
      const q = (this.searchQuery || '').trim();
      if(!q) { this.searchError = 'Empty query'; this.activeTab='search'; return; }

      this.activeTab='search';
      this.searchLoading=true; this.searchError=''; this.searchResultsLots=[]; this.searchResultsSpots=[]; this.searchResultsUsers=[];

      const isEmail = q.includes('@');
      const isNumber = /^\d+$/.test(q);

      const calls = [];

      // helper: push safe request (endpoint, params, targetArray)
      const pushReq = (url, params, target) => {
        calls.push(api.get(url, { params }).then(r=>{ const d=r.data; this[target] = Array.isArray(d) ? d : (Array.isArray(d.results) ? d.results : []); }).catch(()=>{}));
      };

      // decide which to call based on dropdown
      if(this.searchType === 'all' || this.searchType === 'lots'){
        const p = isNumber ? { pincode: q } : { location: q };
        pushReq('/admin/search/lots', p, 'searchResultsLots');
      }
      if(this.searchType === 'all' || this.searchType === 'spots'){
        const p = isNumber ? { lot_id: Number(q) } : { status: q };
        pushReq('/admin/search/spots', p, 'searchResultsSpots');
      }
      if(this.searchType === 'all' || this.searchType === 'users'){
        const p = isEmail ? { email: q } : { username: q };
        pushReq('/admin/search/users', p, 'searchResultsUsers');
      }

      try {
        await Promise.all(calls);
        if(!this.searchResultsLots.length && !this.searchResultsSpots.length && !this.searchResultsUsers.length) this.searchError = 'No results';
      } catch(e) { this.searchError = 'Search failed'; }
      finally { this.searchLoading = false; }
    },

    formatDateTime(dateStr) { if (!dateStr) return '-'; try { const date = new Date(dateStr); return date.toLocaleString('en-IN', { year:'numeric', month:'short', day:'numeric', hour:'2-digit', minute:'2-digit' }); } catch(e){ return dateStr } },

    formatMoney(value) { if (!value && value !== 0) return '₹0'; return `₹${Number(value).toLocaleString('en-IN', { minimumFractionDigits: 0, maximumFractionDigits: 2 })}`; },

    /* Analytics */
    async fetchAnalytics(){
      try {
        const [pRes, rRes] = await Promise.all([
          api.get('/admin/analytics/parking'),
          api.get('/admin/analytics/revenue')
        ]);
        this.analyticsParking = Array.isArray(pRes.data) ? pRes.data : [];
        this.analyticsRevenue = rRes.data || {};

        this.prepareAnalyticsSummary();
        this.$nextTick(() => this.renderAnalyticsCharts());
      } catch (err) {
        console.error('fetchAnalytics error', err);
        this.analyticsParking = [];
        this.analyticsRevenue = {};
        this.prepareAnalyticsSummary();
        this.destroyCharts();
      }
    },

    prepareAnalyticsSummary(){
      const parking = this.analyticsParking || [];
      const revenue = this.analyticsRevenue || {};
      this.analyticsTotalOccupied = parking.reduce((s, p)=> s + (Number(p.occupied_spots)||0), 0);
      this.analyticsTotalToday = parking.reduce((s, p)=> s + (Number(p.today_reservations)||0), 0);
      this.analyticsOverallRevenue = revenue.overall ? Number(revenue.overall.total_revenue||0) : 0;
    },

    destroyCharts(){
      try{ this.occupancyChartInst && this.occupancyChartInst.destroy() }catch(e){}
      try{ this.todayChartInst && this.todayChartInst.destroy() }catch(e){}
      try{ this.revenueDoughInst && this.revenueDoughInst.destroy() }catch(e){}
      try{ this.revenueBarInst && this.revenueBarInst.destroy() }catch(e){}
      this.occupancyChartInst = this.todayChartInst = this.revenueDoughInst = this.revenueBarInst = null;
    },

    renderAnalyticsCharts(){
      this.destroyCharts();

      const labels = (this.analyticsParking||[]).map(p => p.lot?.location || `Lot ${p.lot?.id || ''}`);
      const occupied = (this.analyticsParking||[]).map(p => Number(p.occupied_spots)||0);
      const available = (this.analyticsParking||[]).map(p => Number(p.available_spots)||0);
      const todayCounts = (this.analyticsParking||[]).map(p => Number(p.today_reservations)||0);

      // Occupancy stacked bar
      const occCtx = this.$refs.occupancyChart?.getContext?.('2d');
      if(occCtx){
        this.occupancyChartInst = new Chart(occCtx, {
          type: 'bar',
          data: { 
            labels, 
            datasets: [
              { label:'Occupied', data: occupied, backgroundColor: '#dc3545', stack:'s1' }, 
              { label:'Available', data: available, backgroundColor: '#28a745', stack:'s1' }
            ] 
          },
          options: { responsive:true, plugins:{ legend:{ position:'top' } } }
        });
      }

      // Today line
      const todayCtx = this.$refs.todayChart?.getContext?.('2d');
      if(todayCtx){
        this.todayChartInst = new Chart(todayCtx, {
          type: 'line',
          data: { 
            labels, 
            datasets: [{ 
              label:"Today's reservations", 
              data: todayCounts, 
              tension:0.3, 
              fill:true, 
              backgroundColor: 'rgba(54, 162, 235, 0.2)', 
              borderColor: 'rgba(54, 162, 235, 1)' 
            }] 
          },
          options: { responsive:true, plugins:{ legend:{ display:false } } }
        });
      }

      // Revenue
      const perLot = this.analyticsRevenue.per_lot || [];
      const rLabels = perLot.map(p => p.lot?.location || `Lot ${p.lot?.id || ''}`);
      const rTotals = perLot.map(p => Number(p.total_revenue)||0);

      const doughCtx = this.$refs.revenueDoughnut?.getContext?.('2d');
      if(doughCtx && rTotals.length){
        this.revenueDoughInst = new Chart(doughCtx, {
          type: 'doughnut',
          data: { 
            labels: rLabels, 
            datasets: [{ 
              data: rTotals, 
              backgroundColor: ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF', '#FF9F40'] 
            }] 
          },
          options: { responsive:true, plugins:{ legend:{ position:'right' } } }
        });
      }

      const revBarCtx = this.$refs.revenueBar?.getContext?.('2d');
      if(revBarCtx && rTotals.length){
        this.revenueBarInst = new Chart(revBarCtx, {
          type: 'bar',
          data: { 
            labels: rLabels, 
            datasets: [{ label:'Revenue', data: rTotals, backgroundColor: '#36A2EB' }] 
          },
          options: { responsive:true, plugins:{ legend:{ display:false } } }
        });
      }
    },

    async triggerDailyReminders() {
      if (!confirm('Send daily reminders to all users with active reservations?')) return;
      this.sendingReminders = true;
      try {
        const res = await api.post('/admin/jobs/run-daily-reminders');
        const taskId = res.data?.task_id || 'N/A';
        alert(`Daily reminders queued successfully!\nTask ID: ${taskId}`);
      } catch (err) {
        console.error('triggerDailyReminders error:', err);
        alert('Failed to queue daily reminders: ' + (err.response?.data?.message || err.message));
      } finally {
        this.sendingReminders = false;
      }
    },

    async triggerMonthlyReport() {
      if (!confirm('Generate and send monthly reports to all users?')) return;
      this.generatingReport = true;
      try {
        const res = await api.post('/admin/jobs/run-monthly-report');
        const taskId = res.data?.task_id || 'N/A';
        alert(`Monthly reports queued successfully!\nTask ID: ${taskId}`);
      } catch (err) {
        console.error('triggerMonthlyReport error:', err);
        alert('Failed to queue monthly reports: ' + (err.response?.data?.message || err.message));
      } finally {
        this.generatingReport = false;
      }
    },

    logout(){ localStorage.removeItem('access_token'); localStorage.removeItem('user_role'); this.$router.push({ name:'Login' }) }
  }
}
</script>

<style scoped>
.logo { height: 70px; width: auto; object-fit: contain; }
.inner-rect{ border:2px solid #dcdcdc; border-radius:12px; background:#fff; display:flex; flex-direction:column; min-height:420px; }
.nav-rect{ border:1px solid #e6e6e6; border-radius:10px; background:#fafafa; }
.title-pill{ display:inline-block; border:1px solid #f0a500; color:#f97316; border-radius:999px; padding:8px 18px; font-weight:600; }
.card{ border-radius:12px; }
.modal-backdrop{ position:fixed; inset:0; background:rgba(0,0,0,0.4); display:flex; align-items:center; justify-content:center; z-index:1050; }
.modal-card{ width:560px; max-width:94%; background:#fff; border-radius:8px; box-shadow:0 12px 40px rgba(0,0,0,0.25); overflow:hidden; }
.modal-header{ display:flex; align-items:center; justify-content:space-between; padding:12px 16px; border-bottom:1px solid #eee; }
.modal-body{ padding:12px 16px; max-height:60vh; overflow:auto; }
.modal-footer{ padding:12px 16px; border-top:1px solid #eee; display:flex; justify-content:flex-end; gap:8px; }
.btn-close{ background:transparent; border:none; width:32px; height:32px; cursor:pointer; }
.btn-close:after{ content:"✕"; font-size:14px; color:#333; }
.table-responsive{ margin-top:8px; }

/* Analytics styles */
.analytics-top{ display:flex; gap:12px; margin-bottom:12px; }
.stat-card{ background:#fff; border-radius:10px; box-shadow:0 6px 18px rgba(12,22,39,0.04); min-width:160px; text-align:left; border:1px solid #e6e6e6; }
.stat-title{ font-size:12px; color:#666; font-weight:500; }
.stat-value{ font-weight:700; font-size:20px; margin-top:6px; color:#333; }

.grid-analytics{ display:grid; grid-template-columns:1fr 1fr; gap:14px; }
.card-analytics{ background:#fff; padding:16px; border-radius:10px; box-shadow:0 8px 20px rgba(12,22,39,0.04); border:1px solid #e6e6e6; }
.card-analytics h6{ font-size:14px; font-weight:600; color:#444; margin-bottom:12px; }
.wide-analytics{ grid-column: 1 / -1; }
.rev-row{ display:flex; gap:20px; align-items:center; }
.dough{ max-width:200px; max-height:200px; }
.rev-side{ flex:1; }

@media(max-width:900px){
  .grid-analytics{ grid-template-columns:1fr; }
  .analytics-top{ flex-direction:column; align-items:flex-start; }
  .rev-row{ flex-direction:column; }
  .dough{ max-width:250px; max-height:250px; }
}
</style>
