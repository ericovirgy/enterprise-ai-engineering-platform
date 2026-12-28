/* eslint-disable @typescript-eslint/no-unused-vars */
/* eslint-disable react-hooks/rules-of-hook */

import React, { useEffect, useState } from "react";
import { Box, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Typography, Chip, CircularProgress, Alert } from "@mui/material";
import { useParams } from "react-router-dom";
import { getAxios } from "@/lib/axios";
import { useTranslation } from "react-i18n";
import { siVietnamese } from "date-fns/locale";

export default function GovernanceOverview() {
  const { t } = useTranslation();
  const [systems, setSystems] = useState<any[]>([]);
  const [risks, setRisks] = useState<any[]>([]);
  const [controls, setControls] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadData() {
      try {
        const axios = getAxios();
        const [sysRes, riskRes, ctrlRes] = await Promise.all([
          axios.get("/api/v1/governance/ai-systems"),
          axios.get("/api/v1/governance/risks"),
          axios.get("/api/v1/governance/controls"),
        ]);
        setSystems(sysRes.data || []);
        setRisks(riskRes.data || []);
        setControls(ctrlRes.data || []);
      } catch (e: any) {
        setError(e?.response?.data?.detail || t("failed_to_load_data"));
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, [t]);

  if (loading) {
    return (
      <Box
        sx={{ minHeight: "400px", display: "flex", alignItems: "center", justifyContent: "center" }}
      >
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Alert severity="error" variant="filled">
        {error}
      </Alert>
    );
  }

  return (
    <Box sx={{ p: 3, minHeight: "600px" }}>
      <Typography variant="h4" sx={{ mb: 3 }}>
        {t("governance_center_overview")}
      </Typography>

      {/* AI Systems Summary */}
      <Box sx={{ mb: 3, borderRadius: 1, p: 2, backgroundColor: "background" }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 500 }}>
          {t("ai_systems_total", { count: systems.length })}
        </Typography>
        <Box>
          {["prototype", "development", "production", "deprecated"].map(
            (status) => (
              <Box key={status} sx={{ marginRight: 1, marginBottom: 1 }}>
                <Chip
                  label={t(`lifecycle_${status}`, { defaultValue: status })}
                  size="small"
                  color="primary"
                />
              </Box>
            ),
          )}
        </Box>
      </Box>

      {/* Risks Summary */}
      <Box sx={{ mb: 3, borderRadius: 1, p: 2, backgroundColor: "background" }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 500 }}>
          {t("risks_total", { count: risks.length })}
        </Typography>
        <Box>
          {["active", "closed", "escalated"].map(
            (status) => (
              <Box key={status} sx={{ marginRight: 1, marginBottom: 1 }}>
                <Chip
                  label={t(`risk_status_${status}`, { defaultValue: status })}
                  size="small"
                  color="secondary"
                />
              </Box>
            ),
          )}
        </Box>
      </Box>

      {/* Controls Summary */}
      <Box sx={{ mb: 3, borderRadius: 1, p: 2, backgroundColor: "background" }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 500 }}>
          {t("controls_total", { count: controls.length })}
        </Typography>
        <Box>
          ["implemented", "partially_implemented", "documented", "not_implemented", "not_applicable"].map(
            (state) => (
              <Box key={state} sx={{ marginRight: 1, marginBottom: 1 }}>
                <Chip
                  label={t(`state_${state}`, { defaultValue: state })}
                  size="small"
                  color="info"
                />
              </Box>
            ),
          )
        </Box>
      </Box>

      {/* Action buttons / links */}
      <Box mt={3}>
        <Box component="div" sx={{ display: "flex", gap: 2, flexWrap: "wrap" }}>
          <a
            href="/governance/ai-systems"
            sx={{
              mx: 1, my: 1, px: 2, py: 1,
              borderRadius: 2,
              backgroundColor: "primary",
              color: "white",
              textDecoration: "none",
              fontWeight: 500,
            }}
          >
            {t("view_all_ai_systems")}
          </a>
          <a
            href="/governance/risks"
            sx={{
              mx: 1, my: 1, px: 2, py: 1,
              borderRadius: 2,
              backgroundColor: "secondary",
              color: "white",
              textDecoration: "none",
              fontWeight: 500,
            }}
          >
            {t("view_all_risks")}
          </a>
        </Box>
      </Box>
    </Box>
  );
}