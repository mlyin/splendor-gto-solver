import React from 'react';
import {
  SEAT_COLORS,
  type ActionData,
  type BoardSlotData,
  type CityData,
  type GemColor,
  type NobleData,
} from '../types';
import { StrongholdTowerIcon } from './SplendorIcons';

interface SplendorCardProps {
  slot: BoardSlotData;
  gtoBadge?: { freq: number; kind: string };
  isCoachTop?: boolean;
  buyAction?: ActionData;
  reserveAction?: ActionData;
  specialAction?: ActionData;
  onExecute: (action: ActionData) => void;
}

/** Real physical Splendor Development Card (Base 0..89 & Orient 90..119) */
export const SplendorCard: React.FC<SplendorCardProps> = ({
  slot,
  gtoBadge,
  isCoachTop = false,
  buyAction,
  reserveAction,
  specialAction,
  onExecute,
}) => {
  const card = slot.card;
  if (!card) {
    return (
      <div className={`spl-card empty ${slot.is_orient_slot ? 'orient' : ''}`}>
        <span>Empty</span>
      </div>
    );
  }

  const isBuyable = !!buyAction;
  const isSpecial = !!specialAction;

  return (
    <div
      className={`spl-card ${card.is_orient ? 'orient' : 'base'} ${
        isBuyable ? 'affordable' : ''
      } ${isSpecial ? 'special-target' : ''} ${isCoachTop ? 'coach-top-card' : ''}`}
      onClick={() => {
        if (specialAction) onExecute(specialAction);
        else if (buyAction) onExecute(buyAction);
      }}
      title={`Card #${card.id + 1} (${card.points} VP)${isBuyable ? ' — Click to Buy' : ''}`}
    >
      <img
        src={`/cards/dev/${card.id}.jpg`}
        alt={`Splendor Card ${card.id + 1}`}
        className="spl-card-img"
        draggable={false}
      />

      {/* Stronghold Tower Miniatures placed directly on the card */}
      {slot.stronghold_owner !== null && slot.stronghold_count > 0 && (
        <div
          className="spl-strongholds"
          title={`Occupied by Player ${slot.stronghold_owner + 1} (${slot.stronghold_count}/3)`}
        >
          {Array.from({ length: slot.stronghold_count }).map((_, i) => (
            <StrongholdTowerIcon
              key={i}
              color={SEAT_COLORS[slot.stronghold_owner!]}
              size={16}
            />
          ))}
        </div>
      )}

      {/* Solver GTO Frequency Tag */}
      {gtoBadge && (
        <div className={`spl-gto-pill ${gtoBadge.freq >= 0.45 ? 'high' : 'mid'}`}>
          {gtoBadge.kind} {Math.round(gtoBadge.freq * 100)}%
        </div>
      )}

      {/* Hover Action Overlay */}
      {(buyAction || reserveAction || specialAction) && (
        <div className="spl-card-actions" onClick={(e) => e.stopPropagation()}>
          {specialAction && (
            <button
              className="mini-btn accent"
              onClick={() => onExecute(specialAction)}
            >
              {specialAction.type === 'cascade_take'
                ? 'Take Free'
                : specialAction.type === 'place_stronghold'
                ? '+Tower'
                : specialAction.type === 'remove_stronghold'
                ? 'Remove'
                : 'Conquest!'}
            </button>
          )}
          {buyAction && (
            <button className="mini-btn buy" onClick={() => onExecute(buyAction)}>
              Buy
            </button>
          )}
          {reserveAction && (
            <button className="mini-btn res" onClick={() => onExecute(reserveAction)}>
              Reserve
            </button>
          )}
        </div>
      )}
    </div>
  );
};

/** Real physical Splendor Deck Back (Tier 1 Green, Tier 2 Yellow, Tier 3 Blue, Orient Red 1-3) */
export const SplendorDeckBack: React.FC<{
  tier: number;
  isOrient: boolean;
  count: number;
  isCoachTop?: boolean;
  blindReserveAction?: ActionData;
  onExecute: (action: ActionData) => void;
}> = ({ tier, isOrient, count, isCoachTop = false, blindReserveAction, onExecute }) => {
  const src = isOrient
    ? `/cards/backs/orient${tier + 1}.jpg`
    : `/cards/backs/tier${tier + 1}.jpg`;
  return (
    <div className={`spl-deck-back ${count === 0 ? 'empty-deck' : ''} ${isCoachTop ? 'coach-top-card' : ''}`}>
      <img src={src} alt={`Tier ${tier + 1} deck`} className="spl-deck-img" draggable={false} />
      <div className="deck-count-pill">{count}</div>
      {isCoachTop && <div className="spl-gto-pill high">COACH</div>}
      {blindReserveAction && (
        <button
          className="deck-blind-btn"
          onClick={() => onExecute(blindReserveAction)}
          title="Blind reserve top card (+1 Gold)"
        >
          Reserve
        </button>
      )}
    </div>
  );
};

/** Real physical Square Noble Tile */
export const SplendorNobleTile: React.FC<{ noble: NobleData }> = ({ noble }) => (
  <div className="spl-noble-tile" title={`Noble Patron: ${noble.points} VP`}>
    <img
      src={`/cards/nobles/${noble.id}.jpg`}
      alt={`Noble ${noble.id + 1}`}
      className="spl-tile-img"
      draggable={false}
    />
  </div>
);

/** Real physical Panoramic Cities of Splendor Tile */
export const SplendorCityTile: React.FC<{ city: CityData }> = ({ city }) => (
  <div className="spl-city-tile" title={`${city.name} (${city.points_req} VP)`}>
    <img
      src={`/cards/cities/${city.id}.jpg`}
      alt={city.name}
      className="spl-tile-img"
      draggable={false}
    />
  </div>
);

/** Real physical Splendor Gem Token Chip */
export const SplendorGemChip: React.FC<{
  color: GemColor | 'gold';
  count: number;
  selectedCount?: number;
  coachCount?: number;
  disabled?: boolean;
  onClick?: () => void;
  title?: string;
}> = ({ color, count, selectedCount = 0, coachCount = 0, disabled = false, onClick, title }) => {
  const Tag = onClick ? 'button' : 'div';
  return (
    <Tag
      className={`spl-chip ${selectedCount > 0 ? 'selected' : ''} ${
        coachCount > 0 ? 'coach-rec-chip' : ''
      } ${count === 0 ? 'empty' : ''} ${color === 'gold' ? 'chip-gold' : ''}`}
      {...(onClick ? { onClick, disabled } : {})}
      title={title}
    >
      <img
        src={`/cards/tokens/${color}.jpg`}
        alt={`${color} gem token`}
        className="spl-chip-img"
        draggable={false}
      />
      <span className="spl-chip-count">{count}</span>
      {coachCount > 0 && (
        <span className="coach-chip-tag">{coachCount === 2 ? 'COACH ×2' : 'COACH'}</span>
      )}
      {selectedCount > 0 && <span className="sel-badge">+{selectedCount}</span>}
    </Tag>
  );
};
