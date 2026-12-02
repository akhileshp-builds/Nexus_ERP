import api from "./api.js";

const itemService = {
  async list(params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== "" && v !== undefined && v !== null)
    );
    const res = await api.get("/items/", { params: cleanParams });
    return res.data?.data;
  },

  async retrieve(id) {
    const res = await api.get(`/items/${id}/`);
    return res.data?.data;
  },

  async create(payload) {
    const res = await api.post("/items/", payload);
    return res.data?.data;
  },

  async update(id, payload) {
    const res = await api.patch(`/items/${id}/`, payload);
    return res.data?.data;
  },

  async deactivate(id) {
    const res = await api.delete(`/items/${id}/`);
    return res.data?.data;
  },

  async uploadImage(id, file) {
    const formData = new FormData();
    formData.append("image", file);
    const res = await api.post(`/items/${id}/image/`, formData, {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    });
    return res.data?.data;
  },
};

export default itemService;
