import React from 'react';
import type { GemColor } from '../types';

/** Faceted vector gemstone matching physical Splendor gems */
export const GemIcon: React.FC<{ color: GemColor | 'gold'; size?: number; className?: string }> = ({
  color,
  size = 20,
  className = '',
}) => {
  switch (color) {
    case 'white': // Brilliant-cut Diamond
      return (
        <svg width={size} height={size} viewBox="0 0 32 32" className={className}>
          <defs>
            <linearGradient id="g-dia" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#ffffff" />
              <stop offset="55%" stopColor="#dbeafe" />
              <stop offset="100%" stopColor="#94a3b8" />
            </linearGradient>
          </defs>
          <polygon points="8,5 24,5 30,13 16,29 2,13" fill="url(#g-dia)" stroke="#475569" strokeWidth="1.4" />
          <polygon points="8,5 24,5 21,13 11,13" fill="#ffffff" opacity="0.92" />
          <polygon points="11,13 21,13 16,29" fill="#e2e8f0" opacity="0.85" />
          <polyline points="2,13 30,13" stroke="#64748b" strokeWidth="1" fill="none" />
          <polyline points="8,5 11,13 16,29 21,13 24,5" stroke="#94a3b8" strokeWidth="0.9" fill="none" />
        </svg>
      );
    case 'blue': // Royal Faceted Sapphire
      return (
        <svg width={size} height={size} viewBox="0 0 32 32" className={className}>
          <defs>
            <linearGradient id="g-sap" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#60a5fa" />
              <stop offset="45%" stopColor="#2563eb" />
              <stop offset="100%" stopColor="#1e3a8a" />
            </linearGradient>
          </defs>
          <polygon points="16,2 27,9 27,23 16,30 5,23 5,9" fill="url(#g-sap)" stroke="#172554" strokeWidth="1.4" />
          <polygon points="16,7 22,11 22,21 16,25 10,21 10,11" fill="#3b82f6" stroke="#93c5fd" strokeWidth="0.9" />
          <polygon points="16,7 22,11 16,13 10,11" fill="#bfdbfe" opacity="0.7" />
        </svg>
      );
    case 'green': // Emerald-cut Rectangular Emerald
      return (
        <svg width={size} height={size} viewBox="0 0 32 32" className={className}>
          <defs>
            <linearGradient id="g-eme" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#4ade80" />
              <stop offset="50%" stopColor="#16a34a" />
              <stop offset="100%" stopColor="#14532d" />
            </linearGradient>
          </defs>
          <polygon points="9,3 23,3 27,8 27,24 23,29 9,29 5,24 5,8" fill="url(#g-eme)" stroke="#052e16" strokeWidth="1.4" />
          <rect x="10" y="8" width="12" height="16" rx="1" fill="#22c55e" stroke="#bbf7d0" strokeWidth="0.9" />
          <polygon points="9,3 23,3 22,8 10,8" fill="#86efac" opacity="0.65" />
          <line x1="5" y1="8" x2="10" y2="8" stroke="#86efac" strokeWidth="0.8" />
          <line x1="27" y1="8" x2="22" y2="8" stroke="#86efac" strokeWidth="0.8" />
          <line x1="5" y1="24" x2="10" y2="24" stroke="#14532d" strokeWidth="0.8" />
          <line x1="27" y1="24" x2="22" y2="24" stroke="#14532d" strokeWidth="0.8" />
        </svg>
      );
    case 'red': // Cushion/Teardrop Crimson Ruby
      return (
        <svg width={size} height={size} viewBox="0 0 32 32" className={className}>
          <defs>
            <linearGradient id="g-rub" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#fb7185" />
              <stop offset="45%" stopColor="#dc2626" />
              <stop offset="100%" stopColor="#7f1d1d" />
            </linearGradient>
          </defs>
          <polygon points="16,3 27,12 24,26 16,30 8,26 5,12" fill="url(#g-rub)" stroke="#450a0a" strokeWidth="1.4" />
          <polygon points="16,8 22,14 20,22 16,25 12,22 10,14" fill="#ef4444" stroke="#fecdd3" strokeWidth="0.9" />
          <polygon points="16,3 22,14 16,8 10,14" fill="#fda4af" opacity="0.65" />
        </svg>
      );
    case 'black': // Faceted Obsidian Onyx
      return (
        <svg width={size} height={size} viewBox="0 0 32 32" className={className}>
          <defs>
            <linearGradient id="g-ony" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#64748b" />
              <stop offset="40%" stopColor="#1e293b" />
              <stop offset="100%" stopColor="#090d16" />
            </linearGradient>
          </defs>
          <polygon points="10,4 22,4 28,12 25,25 16,29 7,25 4,12" fill="url(#g-ony)" stroke="#94a3b8" strokeWidth="1.2" />
          <polygon points="12,9 20,9 23,15 16,23 9,15" fill="#334155" stroke="#cbd5e1" strokeWidth="0.8" />
          <polygon points="10,4 22,4 20,9 12,9" fill="#94a3b8" opacity="0.55" />
        </svg>
      );
    case 'gold': // Royal Gold Joker Medallion
      return (
        <svg width={size} height={size} viewBox="0 0 32 32" className={className}>
          <defs>
            <radialGradient id="g-au" cx="35%" cy="30%" r="70%">
              <stop offset="0%" stopColor="#fef08a" />
              <stop offset="55%" stopColor="#eab308" />
              <stop offset="100%" stopColor="#854d0e" />
            </radialGradient>
          </defs>
          <circle cx="16" cy="16" r="13" fill="url(#g-au)" stroke="#713f12" strokeWidth="1.5" />
          <circle cx="16" cy="16" r="9.5" fill="none" stroke="#fef9c3" strokeWidth="1" strokeDasharray="2 1.5" />
          <polygon points="16,9 18.2,13.6 23.2,14.2 19.5,17.6 20.5,22.5 16,20.1 11.5,22.5 12.5,17.6 8.8,14.2 13.8,13.6" fill="#fef9c3" />
        </svg>
      );
  }
};

/** Orient Velvet Gem Satchel icon */
export const SatchelIcon: React.FC<{ size?: number }> = ({ size = 22 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32">
    <path d="M11 6 C11 4, 21 4, 21 6 L19 11 L13 11 Z" fill="#f59e0b" stroke="#78350f" strokeWidth="1.2" />
    <path d="M8 14 C6 20, 7 28, 16 28 C25 28, 26 20, 24 14 L20 11 L12 11 Z" fill="#7e22ce" stroke="#facc15" strokeWidth="1.4" />
    <rect x="11" y="10" width="10" height="3" rx="1.2" fill="#facc15" stroke="#78350f" strokeWidth="0.9" />
    <circle cx="16" cy="19.5" r="3.2" fill="#fde047" opacity="0.9" />
  </svg>
);

/** Orient Double-Gold Voucher icon */
export const DoubleGoldIcon: React.FC<{ size?: number }> = ({ size = 26 }) => (
  <svg width={size} height={size * 0.85} viewBox="0 0 36 28">
    <g transform="translate(0,2)">
      <circle cx="12" cy="12" r="10" fill="#eab308" stroke="#fef08a" strokeWidth="1.4" />
      <circle cx="12" cy="12" r="6.5" fill="none" stroke="#713f12" strokeWidth="1" />
      <text x="12" y="15.5" textAnchor="middle" fontSize="9" fontWeight="900" fill="#422006">Au</text>
    </g>
    <g transform="translate(12,2)">
      <circle cx="12" cy="12" r="10" fill="#facc15" stroke="#fef9c3" strokeWidth="1.4" />
      <circle cx="12" cy="12" r="6.5" fill="none" stroke="#854d0e" strokeWidth="1" />
      <text x="12" y="15.5" textAnchor="middle" fontSize="9" fontWeight="900" fill="#422006">Au</text>
    </g>
  </svg>
);

/** Stronghold Castle Rook Miniature */
export const StrongholdTowerIcon: React.FC<{ color: string; size?: number }> = ({
  color,
  size = 15,
}) => (
  <svg width={size} height={size} viewBox="0 0 24 24">
    <path
      d="M5 4 H8 V7 H10.5 V4 H13.5 V7 H16 V4 H19 V9 L17 11 V18 L19 20 V22 H5 V20 L7 18 V11 L5 9 Z"
      fill={color}
      stroke="#090d16"
      strokeWidth="1.4"
      strokeLinejoin="round"
    />
    <rect x="10.5" y="12.5" width="3" height="4.5" rx="1.5" fill="#090d16" opacity="0.65" />
  </svg>
);

/** Renaissance atmospheric illustration backdrop for Development Cards (varies by Tier, Color & Orient) */
export const CardSceneBackdrop: React.FC<{
  tier: number;
  bonusColor: GemColor | null;
  isOrient: boolean;
  cardId: number;
}> = ({ tier, bonusColor, isOrient, cardId }) => {
  // Authentic Splendor palettes per gem guild
  const palette = isOrient
    ? { bg1: '#5c1414', bg2: '#2d0909', mid: '#991b1b', glow: '#f59e0b', sill: '#1f0707' }
    : bonusColor === 'white'
    ? { bg1: '#52657d', bg2: '#263242', mid: '#8da2be', glow: '#e2e8f0', sill: '#18202c' }
    : bonusColor === 'blue'
    ? { bg1: '#1d4ed8', bg2: '#0f1f4d', mid: '#3b82f6', glow: '#93c5fd', sill: '#0a1333' }
    : bonusColor === 'green'
    ? { bg1: '#166534', bg2: '#0a2e1a', mid: '#22c55e', glow: '#86efac', sill: '#061d10' }
    : bonusColor === 'red'
    ? { bg1: '#991b1b', bg2: '#3f0c0c', mid: '#ef4444', glow: '#fca5a5', sill: '#240707' }
    : { bg1: '#3f3632', bg2: '#1a1513', mid: '#78716c', glow: '#d6d3d1', sill: '#0e0b0a' };

  const gradId = `scene-${cardId}`;

  return (
    <svg
      className="card-scene-svg"
      viewBox="0 0 120 160"
      preserveAspectRatio="xMidYMid slice"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id={gradId} x1="0" y1="0" x2="0.3" y2="1">
          <stop offset="0%" stopColor={palette.bg1} />
          <stop offset="100%" stopColor={palette.bg2} />
        </linearGradient>
        <radialGradient id={`${gradId}-glow`} cx="68%" cy="54%" r="55%">
          <stop offset="0%" stopColor={palette.glow} stopOpacity="0.42" />
          <stop offset="100%" stopColor={palette.bg2} stopOpacity="0" />
        </radialGradient>
      </defs>

      <rect width="120" height="160" fill={`url(#${gradId})`} />
      <rect width="120" height="160" fill={`url(#${gradId}-glow)`} />

      {/* Subtle architectural / landscape scenes matching real Splendor tiers */}
      {isOrient ? (
        // Orient Silk Road Pagoda & Lantern Archway
        <g opacity="0.58">
          <path d="M12 160 L12 96 Q60 64 108 96 L108 160 Z" fill={palette.sill} opacity="0.45" />
          <path d="M38 112 Q68 94 98 112 L92 118 L44 118 Z" fill={palette.sill} />
          <path d="M46 95 Q68 80 90 95 L85 100 L51 100 Z" fill={palette.sill} />
          <path d="M55 81 Q68 70 81 81 L78 85 L58 85 Z" fill={palette.sill} />
          <rect x="52" y="100" width="32" height="60" fill={palette.sill} />
          <circle cx="88" cy="70" r="14" fill={palette.glow} opacity="0.28" />
          <path d="M0 140 Q45 128 120 144 L120 160 L0 160 Z" fill={palette.sill} />
        </g>
      ) : tier === 0 ? (
        // Tier 1: Gem Mine Tunnel, Crystal Cluster & Lantern Glow
        <g opacity="0.62">
          <path d="M0 112 Q30 76 70 86 Q102 94 120 78 L120 160 L0 160 Z" fill={palette.sill} opacity="0.5" />
          {/* Timber mine arch */}
          <path d="M48 160 L54 88 L98 88 L104 160" stroke={palette.sill} strokeWidth="7" fill="none" />
          {/* Sparkling crystal vein */}
          <polygon points="74,132 82,102 90,128 98,112 106,138 70,145" fill={palette.glow} opacity="0.55" />
          <polygon points="82,102 90,128 79,134" fill="#ffffff" opacity="0.35" />
          <path d="M0 136 Q60 124 120 138 L120 160 L0 160 Z" fill={palette.sill} />
        </g>
      ) : tier === 1 ? (
        // Tier 2: Renaissance Trade Galleon / Artisan Guild Arch
        <g opacity="0.6">
          <circle cx="84" cy="74" r="20" fill={palette.glow} opacity="0.24" />
          {/* Tall billowing merchant sails */}
          <path d="M74 62 Q98 84 94 114 L64 114 Q68 88 74 62 Z" fill={palette.glow} opacity="0.48" />
          <path d="M54 76 Q70 92 66 114 L46 114 Q48 94 54 76 Z" fill={palette.mid} opacity="0.55" />
          <line x1="74" y1="58" x2="74" y2="122" stroke={palette.sill} strokeWidth="2.5" />
          {/* Hull & Renaissance sea waves */}
          <path d="M40 118 L104 118 L94 134 L48 134 Z" fill={palette.sill} />
          <path d="M0 136 Q30 128 60 136 T120 136 L120 160 L0 160 Z" fill={palette.sill} />
        </g>
      ) : (
        // Tier 3: Grand Renaissance Cathedral / Venetian Jewel Palace
        <g opacity="0.64">
          <circle cx="76" cy="72" r="26" fill={palette.glow} opacity="0.24" />
          {/* Grand dome & twin spires */}
          <path d="M54 96 Q76 58 98 96 Z" fill={palette.sill} />
          <rect x="74.5" y="54" width="3" height="14" fill={palette.glow} opacity="0.7" />
          <rect x="44" y="88" width="10" height="72" fill={palette.sill} />
          <polygon points="44,88 49,70 54,88" fill={palette.sill} />
          <rect x="98" y="88" width="10" height="72" fill={palette.sill} />
          <polygon points="98,88 103,70 108,88" fill={palette.sill} />
          <rect x="52" y="96" width="48" height="64" fill={palette.sill} />
          {/* Lit arched palace windows */}
          <path d="M62 126 V112 Q66 106 70 112 V126 Z" fill={palette.glow} opacity="0.6" />
          <path d="M74 126 V112 Q78 106 82 112 V126 Z" fill={palette.glow} opacity="0.6" />
          <path d="M86 126 V112 Q90 106 94 112 V126 Z" fill={palette.glow} opacity="0.6" />
        </g>
      )}
    </svg>
  );
};

/** Stylized Renaissance Noble Portrait artwork (unique per Noble ID 0..9) */
export const NoblePortraitSvg: React.FC<{ id: number }> = ({ id }) => {
  const palettes = [
    ['#581c87', '#c084fc', '#fef08a'],
    ['#7f1d1d', '#f87171', '#fde047'],
    ['#1e3a8a', '#60a5fa', '#fef08a'],
    ['#14532d', '#4ade80', '#fde047'],
    ['#78350f', '#fbbf24', '#fffbeb'],
    ['#4c1d95', '#a78bfa', '#f59e0b'],
    ['#831843', '#f472b6', '#fef08a'],
    ['#164e63', '#22d3ee', '#fde047'],
    ['#3b0764', '#e879f9', '#fbbf24'],
    ['#312e81', '#818cf8', '#fde047'],
  ];
  const [bg, robe, gold] = palettes[id % palettes.length];
  const hasCrown = id % 2 === 0;

  return (
    <svg className="noble-art-svg" viewBox="0 0 80 88" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <defs>
        <radialGradient id={`nb-${id}`} cx="55%" cy="35%" r="75%">
          <stop offset="0%" stopColor={robe} stopOpacity="0.45" />
          <stop offset="100%" stopColor={bg} />
        </radialGradient>
      </defs>
      <rect width="80" height="88" fill={`url(#nb-${id})`} />
      {/* Royal shoulders & velvet cape */}
      <path d="M12 88 C16 64, 28 56, 46 56 C64 56, 74 64, 78 88 Z" fill={robe} opacity="0.85" />
      <path d="M32 58 L46 72 L60 58" fill="none" stroke={gold} strokeWidth="2.5" />
      {/* Collar ruff */}
      <ellipse cx="46" cy="56" rx="13" ry="4.5" fill="#f8fafc" opacity="0.9" />
      {/* Portrait head */}
      <ellipse cx="46" cy="39" rx="12" ry="14" fill="#f3d2b3" stroke="#92400e" strokeWidth="0.8" />
      {/* Noble headwear (crown or feathered Renaissance beret) */}
      {hasCrown ? (
        <polygon points="34,29 36,18 41,24 46,15 51,24 56,18 58,29" fill={gold} stroke="#78350f" strokeWidth="1" />
      ) : (
        <path d="M31 30 C32 18, 60 16, 63 29 C55 26, 37 26, 31 30 Z" fill="#1e1b4b" stroke={gold} strokeWidth="1.2" />
      )}
    </svg>
  );
};

/** Panoramic European Renaissance City Skyline silhouette (unique per City tile_pair 0..6) */
export const CitySkylineSvg: React.FC<{ tilePair: number }> = ({ tilePair }) => {
  const skies = [
    ['#1e3a5f', '#d97706'], // Bruges
    ['#312e81', '#e11d48'], // Lyon
    ['#0f4c5c', '#f59e0b'], // Lisbon
    ['#7c2d12', '#fbbf24'], // Seville
    ['#1e3a8a', '#38bdf8'], // Venice
    ['#581c87', '#f97316'], // Florence
    ['#14532d', '#eab308'], // Pisa
  ];
  const [sky1, sky2] = skies[tilePair % skies.length];
  return (
    <svg className="city-art-svg" viewBox="0 0 180 86" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <defs>
        <linearGradient id={`ct-${tilePair}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={sky1} />
          <stop offset="100%" stopColor={sky2} stopOpacity="0.65" />
        </linearGradient>
      </defs>
      <rect width="180" height="86" fill={`url(#ct-${tilePair})`} />
      <circle cx="140" cy="26" r="15" fill="#fef08a" opacity="0.28" />
      {/* Renaissance towers, domes & bridges */}
      <path
        d="M0 86 V62 H18 V44 L24 30 L30 44 V60 H50 V52 Q66 32 82 52 V62 H98 V34 H110 V62 H126 V48 L138 38 L150 48 V64 H164 V26 L170 18 L176 26 V86 Z"
        fill="#111827"
        opacity="0.72"
      />
    </svg>
  );
};
