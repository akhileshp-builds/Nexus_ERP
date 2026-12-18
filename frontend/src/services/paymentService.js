import api from "./api.js";

const paymentService = {
  async list(params = {}) {
    const res = await api.get("/payments/", { params });
    return res.data?.data;
  },
  async create(payload) {
    const res = await api.post("/payments/", payload);
    return res.data?.data;
  },
  async update(id, payload) {
    const res = await api.patch(`/payments/${id}/`, payload);
    return res.data?.data;
  },
  async remove(id) {
    return api.delete(`/payments/${id}/`);
  },
  async post(id) {
    const res = await api.post(`/payments/${id}/post/`);
    return res.data?.data;
  },
  async reverse(id) {
    const res = await api.post(`/payments/${id}/reverse/`);
    return res.data?.data;
  },
};

export default paymentService;
