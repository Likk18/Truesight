import React from 'react';
import { FusionMeter } from '../../components/charts/fusion-meter';

interface FusionHeroProps {
  fusionSnapshot?: any;
  evidenceInconsistencyIndex?: number | null;
}

export const FusionHero: React.FC<FusionHeroProps> = ({
  fusionSnapshot,
  evidenceInconsistencyIndex = null,
}) => {
  return (
    <div aria-label="Truth Verification Score" className="h-full min-h-0">
      <FusionMeter
        fusionIndex={fusionSnapshot?.fusion_index}
        displayState={fusionSnapshot?.display_state}
        agreement={fusionSnapshot?.agreement}
        rationale={fusionSnapshot?.rationale}
        modalitySignals={fusionSnapshot?.modality_signals}
        evidenceInconsistencyIndex={evidenceInconsistencyIndex}
      />
    </div>
  );
};
