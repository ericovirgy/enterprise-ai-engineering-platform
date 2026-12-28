import React from "react";
import { Segment, Spinner } from "semantic-ui-react";

export const LoadingState: React.FC = () => {
  return (
    <Segment padded textAlign="center">
      <Spinner active placeholder="Carregando..." />
    </Segment>
  );
};