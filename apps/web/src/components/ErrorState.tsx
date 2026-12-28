import React from "react";
import { Segment, Card, Header } from "semantic-ui-react";

export const ErrorState: React.FC<{ error: string }> = ({ error }) => {
  return (
    <Segment padded textAlign="center">
      <Card error>
        <Card.Content>
          <Header as="h2">Erro</Header>
          <Paragraph>{error}</Paragraph>
        </Card.Content>
      </Card>
    </Segment>
  );
};