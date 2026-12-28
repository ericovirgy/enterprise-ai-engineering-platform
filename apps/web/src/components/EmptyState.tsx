import React from "react";
import { Image, Header, Segment } from "semantic-ui-react";

export const EmptyState: React.FC<{
  heading: string;
  description: string;
}> = ({ heading, description }) => {
  return (
    <Segment padded textAlign="center">
      <Image
        src="/images/empty-state.svg"
        size="mini"
        alt=""
        style={{ marginBottom: 16 }}
      />
      <Header as="h2">{heading}</Header>
      <Paragraph>{description}</Paragraph>
    </Segment>
  );
};