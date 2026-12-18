import api from "./api.js";

const accountingService = {
  async journalEntries(params = {}) {
    const res = await api.get("/accounting/journal-entries/", { params });
    return res.data?.data;
  },
  async supplierOutstanding(params = {}) {
    const res = await api.get("/accounting/supplier-outstanding/", { params });
    return res.data?.data;
  },
};

export default accountingService;
