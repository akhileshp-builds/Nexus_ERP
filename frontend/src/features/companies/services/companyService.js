import api from "../../../services/api.js";

const companyService = {
  async getActiveCompany() {
    const res = await api.get("/companies/me/");
    return res.data?.data;
  },

  async updateCompany(id, payload) {
    const res = await api.patch(`/companies/${id}/`, payload);
    return res.data?.data;
  },

  async uploadLogo(file) {
    const formData = new FormData();
    formData.append("logo", file);
    const res = await api.post("/companies/logo/", formData, {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    });
    return res.data?.data;
  },
};

export default companyService;
