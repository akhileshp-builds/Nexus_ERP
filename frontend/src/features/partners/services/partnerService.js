import api from "../../../services/api.js";

const partnerService = {
  async list(params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== "" && v !== undefined && v !== null)
    );
    const res = await api.get("/partners/", { params: cleanParams });
    return res.data?.data;
  },

  async retrieve(id) {
    const res = await api.get(`/partners/${id}/`);
    return res.data?.data;
  },

  async create(payload) {
    const res = await api.post("/partners/", payload);
    return res.data?.data;
  },

  async update(id, payload) {
    const res = await api.patch(`/partners/${id}/`, payload);
    return res.data?.data;
  },

  async activate(id) {
    const res = await api.post(`/partners/${id}/activate/`);
    return res.data?.data;
  },

  async deactivate(id) {
    const res = await api.post(`/partners/${id}/deactivate/`);
    return res.data?.data;
  },

  async nextCode(partnerType = "CUSTOMER") {
    const res = await api.get("/partners/next-code/", {
      params: { partner_type: partnerType },
    });
    return res.data?.data;
  },
};

export default partnerService;
