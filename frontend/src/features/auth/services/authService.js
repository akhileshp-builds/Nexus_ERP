import api from "../../../services/api.js";

const authService = {
  async login(payload) {
    const res = await api.post("/auth/login/", payload);
    return res.data?.data;
  },

  async register(payload) {
    const res = await api.post("/auth/register/", payload);
    return res.data?.data;
  },

  async me() {
    const res = await api.get("/auth/me/");
    return res.data?.data;
  },

  async changePassword(payload) {
    const res = await api.post("/auth/change-password/", payload);
    return res.data?.data;
  },

  async switchCompany(companyId) {
    const res = await api.post("/auth/switch-company/", { company_id: companyId });
    return res.data?.data;
  },
};

export default authService;
