import api from "./api.js";

const ledgerService = {
  async list(params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== "" && v !== undefined && v !== null)
    );
    const res = await api.get("/ledgers/", { params: cleanParams });
    return res.data?.data;
  },

  async retrieve(id) {
    const res = await api.get(`/ledgers/${id}/`);
    return res.data?.data;
  },

  async create(payload) {
    const res = await api.post("/ledgers/", payload);
    return res.data?.data;
  },

  async update(id, payload) {
    const res = await api.patch(`/ledgers/${id}/`, payload);
    return res.data?.data;
  },

  async deactivate(id) {
    const res = await api.delete(`/ledgers/${id}/`);
    return res.data?.data;
  },
};

export default ledgerService;
