import api from "./api.js";

const purchaseService = {
  async list(params = {}) {
    const res = await api.get("/purchases/", { params });
    return res.data?.data;
  },
  async create(payload) {
    const res = await api.post("/purchases/", payload);
    return res.data?.data;
  },
  async update(id, payload) {
    const res = await api.patch(`/purchases/${id}/`, payload);
    return res.data?.data;
  },
  async remove(id) {
    return api.delete(`/purchases/${id}/`);
  },
};

export default purchaseService;
