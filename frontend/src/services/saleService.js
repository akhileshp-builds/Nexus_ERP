import api from "./api.js";

const saleService = {
  async list(params = {}) {
    const res = await api.get("/sales/", { params });
    return res.data?.data;
  },
  async create(payload) {
    const res = await api.post("/sales/", payload);
    return res.data?.data;
  },
  async update(id, payload) {
    const res = await api.patch(`/sales/${id}/`, payload);
    return res.data?.data;
  },
  async remove(id) {
    const res = await api.delete(`/sales/${id}/`);
    return res.data?.data;
  },
};

export default saleService;
