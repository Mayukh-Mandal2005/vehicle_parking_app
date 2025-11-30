<template>
  <div class="page bg-light min-vh-100">
    <header class="py-4 bg-white border-bottom">
      <div class="container d-flex justify-content-between align-items-center">
        <div class="d-flex align-items-center gap-3">
          <img src="@/assets/logo.png" alt="Logo" class="logo" />
          <div>
            <h4 class="mb-0 fw-bold">Vehicle Parking System</h4>
            <small class="text-muted">User Dashboard</small>
          </div>
        </div>
        <button class="btn btn-danger" @click="handleLogout">Logout</button>
      </div>
    </header>

    <div class="container my-4">
      <div class="inner-rect p-4">
        <ul class="nav nav-tabs mb-4 justify-content-center">
          <li class="nav-item" v-for="tab in tabs" :key="tab.key">
            <a class="nav-link" :class="{ active: activeTab === tab.key }" @click="activeTab = tab.key">{{ tab.label }}</a>
          </li>
        </ul>

    <!-- Lots Tab -->
    <div v-if="activeTab === 'lots'">
      <h4 class="mb-3">Available Parking Lots</h4>
      <div v-if="lotsLoading" class="text-center py-4"><div class="spinner-border"></div></div>
      <div v-else-if="!lots.length" class="alert alert-info">No parking lots available.</div>
      <div v-else class="row">
        <div v-for="lot in lots" :key="lot.id" class="col-md-6 col-lg-4 mb-3">
          <div class="card">
            <div class="card-body">
              <h5 class="card-title">{{ lot.location }}</h5>
              <p class="mb-1"><strong>Address:</strong> {{ lot.address }}, {{ lot.pincode }}</p>
              <p class="mb-1"><strong>Price:</strong> ₹{{ lot.price_per_hour }}/hour</p>
              <p class="mb-1"><strong>Available:</strong> {{ lot.available_spots }}/{{ lot.total_spots }}</p>
              <button class="btn btn-primary btn-sm mt-2" @click="showReserveModal(lot)" :disabled="!lot.available_spots">Reserve</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Active Reservations Tab -->
    <div v-if="activeTab === 'active'">
      <h4 class="mb-3">Active Reservations</h4>
      <div v-if="activeLoading" class="text-center py-4"><div class="spinner-border"></div></div>
      <div v-else-if="!activeReservations.length" class="alert alert-info">No active reservations.</div>
      <div v-else class="table-responsive">
        <table class="table table-striped">
          <thead><tr><th>ID</th><th>Location</th><th>Spot</th><th>Vehicle</th><th>Status</th><th>Start Time</th><th>Actions</th></tr></thead>
          <tbody>
            <tr v-for="res in activeReservations" :key="res.reservation_id">
              <td>{{ res.reservation_id }}</td>
              <td>{{ res.lot_location }}</td>
              <td>{{ res.spot_number }}</td>
              <td>{{ res.vehicle_type }}</td>
              <td><span class="badge" :class="res.status === 'R' ? 'bg-warning' : 'bg-success'">{{ res.status === 'R' ? 'Reserved' : 'Occupied' }}</span></td>
              <td>{{ res.start_time ? new Date(res.start_time).toLocaleString() : 'Not started' }}</td>
              <td>
                <button v-if="res.status === 'R'" class="btn btn-success btn-sm me-1" @click="occupySpot(res.reservation_id)">Occupy</button>
                <button v-if="res.status === 'O'" class="btn btn-danger btn-sm me-1" @click="releaseSpot(res.reservation_id)">Release</button>
                <button v-if="res.status === 'R'" class="btn btn-secondary btn-sm" @click="cancelReservation(res.reservation_id)">Cancel</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- History Tab -->
    <div v-if="activeTab === 'history'">
      <div class="d-flex justify-content-between align-items-center mb-3">
        <h4>Reservation History</h4>
        <button class="btn btn-success btn-sm" @click="exportHistory">Export CSV</button>
      </div>
      <div v-if="historyLoading" class="text-center py-4"><div class="spinner-border"></div></div>
      <div v-else-if="!history.length" class="alert alert-info">No reservation history.</div>
      <div v-else class="table-responsive">
        <table class="table table-striped">
          <thead><tr><th>ID</th><th>Location</th><th>Spot</th><th>Vehicle</th><th>Start</th><th>End</th><th>Hours</th><th>Price/hr</th><th>Total</th><th>Status</th></tr></thead>
          <tbody>
            <tr v-for="res in history" :key="res.reservation_id">
              <td>{{ res.reservation_id }}</td>
              <td>{{ res.lot_location }}</td>
              <td>{{ res.spot_number }}</td>
              <td>{{ res.vehicle_type }}</td>
              <td>{{ res.start_time ? new Date(res.start_time).toLocaleString() : '-' }}</td>
              <td>{{ res.end_time ? new Date(res.end_time).toLocaleString() : '-' }}</td>
              <td>{{ res.duration_hours || '-' }}</td>
              <td>₹{{ res.price_per_hour }}</td>
              <td>₹{{ res.total_price || 0 }}</td>
              <td><span class="badge" :class="res.status === 'completed' ? 'bg-success' : 'bg-secondary'">{{ res.status }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Analytics Tab -->
    <div v-if="activeTab === 'analytics'">
      <h4 class="mb-3">My Parking Analytics</h4>
      <div v-if="analyticsLoading" class="text-center py-4"><div class="spinner-border"></div></div>
      <div v-else>
        <div class="row mb-4">
          <div class="col-md-3 mb-3" v-for="stat in stats" :key="stat.label">
            <div class="card text-center">
              <div class="card-body">
                <h6>{{ stat.label }}</h6>
                <h3 :class="stat.color">{{ stat.value }}</h3>
              </div>
            </div>
          </div>
        </div>
        <div class="row mb-4">
          <div class="col-md-6 mb-3">
            <div class="card"><div class="card-body"><h6>Total Hours Parked</h6><h3>{{ analytics.total_hours_parked }} hrs</h3></div></div>
          </div>
          <div class="col-md-6 mb-3">
            <div class="card">
              <div class="card-body">
                <h6>Favourite Lot</h6>
                <h5 v-if="analytics.favourite_lot">{{ analytics.favourite_lot.location }} <small class="text-muted">({{ analytics.favourite_lot.reservations }} times)</small></h5>
                <p v-else class="text-muted">No data yet</p>
              </div>
            </div>
          </div>
        </div>
        <div class="row">
          <div class="col-md-8 offset-md-2">
            <div class="card">
              <div class="card-body">
                <h6 class="text-center mb-3">Reservation Status</h6>
                <canvas id="userStatusChart" style="max-height: 300px;"></canvas>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
      </div>
    </div>

    <!-- Reserve Modal -->
    <div v-if="showModal" class="modal d-block" style="background: rgba(0,0,0,0.5)" @click.self="closeReserveModal">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Reserve Parking Spot</h5>
            <button type="button" class="btn-close" @click="closeReserveModal"></button>
          </div>
          <div class="modal-body">
            <p><strong>Location:</strong> {{ selectedLot?.location }}</p>
            <p><strong>Price:</strong> ₹{{ selectedLot?.price_per_hour }}/hour</p>
            <label class="form-label">Vehicle Type</label>
            <select class="form-select" v-model="vehicleType">
              <option value="Car">Car</option>
              <option value="SUV">SUV</option>
              <option value="Truck">Truck</option>
              <option value="Van">Van</option>
              <option value="Motorcycle">Motorcycle</option>
              <option value="Bike">Bike</option>
            </select>
          </div>
          <div class="modal-footer">
            <button class="btn btn-secondary" @click="closeReserveModal">Cancel</button>
            <button class="btn btn-primary" @click="reserveSpot">Reserve</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Payment Modal -->
    <div v-if="showPaymentModal" class="modal d-block" style="background: rgba(0,0,0,0.5)">
      <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content">
          <div class="modal-header bg-primary text-white">
            <h5 class="modal-title">💳 Payment</h5>
          </div>
          <div class="modal-body text-center p-4">
            <div v-if="!paymentSuccess">
              <div class="mb-4">
                <i class="display-1">🚗</i>
                <h4 class="mt-3">Parking Session Completed</h4>
                <p class="text-muted">Thank you for using our parking service</p>
              </div>
              <div class="alert alert-info">
                <h5 class="mb-0">Total Amount: <strong class="text-success">₹{{ paymentAmount }}</strong></h5>
              </div>
              <button class="btn btn-success btn-lg w-100 mt-3" @click="processPayment">
                <strong>Pay Now</strong>
              </button>
            </div>
            <div v-else>
              <div class="mb-3">
                <i class="display-1">✅</i>
                <h4 class="mt-3 text-success">Payment Successful!</h4>
                <p class="text-muted">Your parking session has been completed and paid.</p>
              </div>
              <div class="alert alert-success">
                <p class="mb-0"><strong>Amount Paid: ₹{{ paymentAmount }}</strong></p>
              </div>
              <button class="btn btn-primary btn-lg w-100 mt-3" @click="closePaymentModal">
                Back to Dashboard
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, computed, nextTick, watch } from 'vue';
import { useRouter } from 'vue-router';
import api from '@/services/api';
import { Chart, registerables } from 'chart.js';

Chart.register(...registerables);

export default {
  name: 'UserDashboard',
  setup() {
    const router = useRouter();
    const activeTab = ref('lots');
    const tabs = [
      { key: 'lots', label: 'Available Lots' },
      { key: 'active', label: 'Active Reservations' },
      { key: 'history', label: 'History' },
      { key: 'analytics', label: 'Analytics' }
    ];
    
    const lots = ref([]);
    const activeReservations = ref([]);
    const history = ref([]);
    const analytics = ref({ total_reservations: 0, completed_reservations: 0, active_reservations: 0, total_amount_spent: 0, total_hours_parked: 0, favourite_lot: null });
    
    const lotsLoading = ref(false);
    const activeLoading = ref(false);
    const historyLoading = ref(false);
    const analyticsLoading = ref(false);
    
    const showModal = ref(false);
    const selectedLot = ref(null);
    const vehicleType = ref('Car');

    const showPaymentModal = ref(false);
    const paymentAmount = ref(0);
    const paymentSuccess = ref(false);

    const stats = computed(() => [
      { label: 'Total Reservations', value: analytics.value.total_reservations, color: 'text-primary' },
      { label: 'Completed', value: analytics.value.completed_reservations, color: 'text-success' },
      { label: 'Active Now', value: analytics.value.active_reservations, color: 'text-warning' },
      { label: 'Total Spent', value: `₹${analytics.value.total_amount_spent}`, color: 'text-danger' }
    ]);

    const fetchData = async (url, loadingRef, dataRef) => {
      loadingRef.value = true;
      try {
        const response = await api.get(url);
        dataRef.value = response.data;
      } catch (error) {
        console.error(`Error fetching ${url}:`, error);
        alert(`Failed to fetch data from ${url}`);
      } finally {
        loadingRef.value = false;
      }
    };

    const fetchLots = () => fetchData('/user/lots', lotsLoading, lots);
    const fetchActiveReservations = () => fetchData('/user/reservations/active', activeLoading, activeReservations);
    const fetchHistory = () => fetchData('/user/reservations/history', historyLoading, history);
    const fetchAnalytics = async () => {
      await fetchData('/user/analytics/summary', analyticsLoading, analytics);
      await nextTick();
      renderChart();
    };

    let chartInstance = null;
    const renderChart = () => {
      const canvas = document.getElementById('userStatusChart');
      if (!canvas) return;
      
      if (chartInstance) chartInstance.destroy();
      
      chartInstance = new Chart(canvas, {
        type: 'doughnut',
        data: {
          labels: ['Completed', 'Active'],
          datasets: [{
            data: [
              analytics.value.completed_reservations, 
              analytics.value.active_reservations
            ],
            backgroundColor: ['#28a745', '#ffc107'],
            borderWidth: 2
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: true,
          plugins: {
            legend: {
              position: 'bottom',
              labels: { font: { size: 14 } }
            }
          }
        }
      });
    };

    watch(activeTab, (newTab) => {
      if (newTab === 'analytics' && analytics.value.total_reservations > 0) {
        nextTick(() => renderChart());
      }
    });

    watch(() => analytics.value.total_reservations, () => {
      if (activeTab.value === 'analytics') {
        nextTick(() => renderChart());
      }
    });

    const showReserveModal = (lot) => {
      selectedLot.value = lot;
      showModal.value = true;
    };

    const closeReserveModal = () => {
      showModal.value = false;
      selectedLot.value = null;
      vehicleType.value = 'Car';
    };

    const reserveSpot = async () => {
      try {
        await api.post(`/user/lots/${selectedLot.value.id}/reserve`, { vehicle_type: vehicleType.value });
        alert('Parking spot reserved successfully!');
        closeReserveModal();
        fetchLots();
        fetchActiveReservations();
      } catch (error) {
        alert(error.response?.data?.message || 'Failed to reserve spot');
      }
    };

    const occupySpot = async (id) => {
      try {
        await api.post(`/user/reservations/${id}/occupy`);
        alert('Parking spot occupied successfully!');
        fetchActiveReservations();
        fetchLots();
      } catch (error) {
        alert(error.response?.data?.message || 'Failed to occupy spot');
      }
    };

    const releaseSpot = async (id) => {
      try {
        const response = await api.post(`/user/reservations/${id}/release`);
        const amount = response.data.reservation.total_price || 0;
        
        // Show payment modal
        paymentAmount.value = amount;
        showPaymentModal.value = true;
        paymentSuccess.value = false;
      } catch (error) {
        alert(error.response?.data?.message || 'Failed to release spot');
      }
    };

    const processPayment = () => {
      // Simulate payment processing
      setTimeout(() => {
        paymentSuccess.value = true;
      }, 800);
    };

    const closePaymentModal = () => {
      showPaymentModal.value = false;
      paymentSuccess.value = false;
      paymentAmount.value = 0;
      
      // Refresh data
      fetchActiveReservations();
      fetchLots();
      fetchHistory();
      fetchAnalytics();
    };

    const cancelReservation = async (id) => {
      if (!confirm('Cancel this reservation?')) return;
      try {
        await api.post(`/user/reservations/${id}/cancel`);
        alert('Reservation cancelled successfully!');
        fetchActiveReservations();
        fetchLots();
        fetchHistory();
      } catch (error) {
        alert(error.response?.data?.message || 'Failed to cancel reservation');
      }
    };

    const exportHistory = async () => {
      try {
        const response = await api.post('/user/reservations/export');
        alert(response.data.message);
      } catch (error) {
        alert('Failed to trigger CSV export');
      }
    };

    const handleLogout = () => {
      localStorage.removeItem('token');
      localStorage.removeItem('access_token');
      localStorage.removeItem('user_role');
      router.push('/login');
    };

    onMounted(() => {
      fetchLots();
      fetchActiveReservations();
      fetchHistory();
      fetchAnalytics();
    });

    return {
      activeTab, tabs, lots, lotsLoading, activeReservations, activeLoading, history, historyLoading,
      analytics, analyticsLoading, stats, showModal, selectedLot, vehicleType,
      showReserveModal, closeReserveModal, reserveSpot, occupySpot, releaseSpot, 
      cancelReservation, exportHistory, handleLogout,
      showPaymentModal, paymentAmount, paymentSuccess, processPayment, closePaymentModal
    };
  }
};
</script>

<style scoped>
.logo { height: 65px; width: auto; object-fit: contain; }
.page { background-color: #f8f9fa; }
.inner-rect { 
  border: 2px solid #dcdcdc; 
  border-radius: 12px; 
  background: #fff; 
  box-shadow: 0 2px 8px rgba(0,0,0,0.05);
}
.nav-link { cursor: pointer; }
</style>