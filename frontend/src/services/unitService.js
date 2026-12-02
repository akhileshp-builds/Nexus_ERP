import api from "./api.js";

const unitService = {
  async list(params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== "" && v !== undefined && v !== null)
    );
    const res = await api.get("/units/", { params: cleanParams });
    return res.data?.data;
  },

  async create(payload) {
    const res = await api.post("/units/", payload);
    return res.data?.data;
  },

  async update(id, payload) {
    const res = await api.patch(`/units/${id}/`, payload);
    return res.data?.data;
  },

  async remove(id) {
    const res = await api.delete(`/units/${id}/`);
    return res.data?.data;
  },
};

export default unitService;
