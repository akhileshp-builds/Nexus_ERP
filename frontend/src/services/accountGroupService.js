import api from "./api.js";

const accountGroupService = {
  async list(params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== "" && v !== undefined && v !== null)
    );
    const res = await api.get("/account-groups/", { params: cleanParams });
    return res.data?.data;
  },

  async retrieve(id) {
    const res = await api.get(`/account-groups/${id}/`);
    return res.data?.data;
  },

  async create(payload) {
    const res = await api.post("/account-groups/", payload);
    return res.data?.data;
  },

  async update(id, payload) {
    const res = await api.patch(`/account-groups/${id}/`, payload);
    return res.data?.data;
  },

  async remove(id) {
    const res = await api.delete(`/account-groups/${id}/`);
    return res.data?.data;
  },
};

export default accountGroupService;
