import React, { useEffect, useState } from "react";
import { useParams, useLocation } from "react-router-dom";
import { Card, Row, Col, Spinner, Segment, Button } from "semantic-ui-react";
import { useAuthMode } from "@/auth/AuthModeProvider";
import { useDashboardSummary } from "@/api/hooks";

export const Dashboard: React.FC = () => {
  const { setAuthMode, authMode } = useAuthMode();
  const location = useLocation();
  const [summary, setSummary] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadDashboard = async () => {
      try {
        setLoading(true);
        const response = await fetch("/api/v1/governance/dashboard/summary", {
          credentials: "include",
        });
        if (response.ok) {
          const data = await response.json();
          setSummary(data);
        } else {
          setError("Failed to load dashboard summary");
        }
      } catch (err) {
        setError("Error loading dashboard: " + (err instanceof Error ? err.message : "unknown"));
      } finally {
        setLoading(false);
      }
    };

    loadDashboard();
  }, []);

  if (loading) {
    return (
      <Segment padded>
        <Spinner active placeholder="Carregando dashboard..." />
      </Segment>
    );
  }

  if (error) {
    return (
      <Segment padded>
        <Card error>
          <Card.Content>
            <Header>Erro</Header>
            <Paragraph>{error}</Paragraph>
          </Card.Content>
        </Card>
      </Segment>
    );
  }

  if (!summary) {
    return (
      <Segment padded>
        <EmptyState
          heading="Visão Geral do Dashboard"
          description="Nenhum dado disponível no momento."
        />
      </Segment>
    );
  }

  return (
    <Segment padded>
      <Row>
        <Col width={4}>
          <Card>
            <Card.Header>Sistemas de AI</Card>
            <Card.Content>
              <Paragraph>{summary?.total_ai_systems || 0}</Paragraph>
            </Card.Content>
          </Card>
        </Col>
        <Col width={4}>
          <Card>
            <Card.Header>Riscos Abertos</Card>
            <Card.Content>
              <Paragraph>{summary?.total_open_risks || 0}</Paragraph>
            </Card.Content>
          </Card>
        </Col>
        <Col width={4}>
          <Card>
            <Card.Header>Controles</Card>
            <Card.Content>
              <Paragraph>{summary?.total_controls || 0}</Paragraph>
            </Card.Content>
          </Card>
        </Col>
      </Row>
      <Row>
        <Col width={4}>
          <Card>
            <Card.Header>Evidências</Card>
            <Card.Content>
              <Paragraph>{summary?.total_evidence || 0}</Paragraph>
            </Card.Content>
          </Card>
        </Col>
        <Col width={4}>
          <Card>
            <Card.Header>Modelos Registrados</Card>
            <Card.Content>
              <Paragraph>{summary?.total_models || 0}</Paragraph>
            </Card.Content>
          </Card>
        </Col>
        <Col width={4}>
          <Card>
            <Card.Header>Modo Autenticação</Card>
            <Card.Content>
              <Paragraph>{authMode || 'DEMO'}</Paragraph>
            </Card.Content>
          </Card>
        </Col>
      </Row>
    </Segment>
  );
};