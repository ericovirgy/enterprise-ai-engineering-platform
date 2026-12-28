import React from "react";
import { Card, Statistic, Icon } from "semantic-ui-react";

interface DashboardMetric {
  label: string;
  value: string | number;
  description: string;
  icon: React.ComponentType<{ className?: string }>;
}

export const DashboardMetrics: React.FC<{ metrics: DashboardMetric[] }> = ({
  metrics,
}) => {
  return (
    <div>
      {metrics.map((metric, index) => (
        <Card key={index} style={{ marginBottom: 16 }}>
          <Statistic
            label={metric.label}
            value={typeof metric.value === 'number' ? metric.value.toString() : metric.value}
            description={metric.description}
          >
            <Icon className="icon" />
          </Statistic>
        </Card>
      ))}
    </div>
  );
};