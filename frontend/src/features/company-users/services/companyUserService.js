import api from "../../../services/api.js";

const companyUserService = {
  async list(params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== "" && v !== undefined && v !== null)
    );
    const res = await api.get("/company-users/", { params: cleanParams });
    return res.data?.data;
  },

  async addMember(payload) {
    const res = await api.post("/company-users/", payload);
    return res.data?.data;
  },

  async updateMember(id, payload) {
    const res = await api.patch(`/company-users/${id}/`, payload);
    return res.data?.data;
  },

  async deactivateMember(id) {
    const res = await api.delete(`/company-users/${id}/`);
    return res.data?.data;
  },
};

export default companyUserService;
