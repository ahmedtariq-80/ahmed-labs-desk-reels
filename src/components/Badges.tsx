import React from "react";
import { AbsoluteFill } from "remotion";

export const ConceptAdBadge: React.FC<{ label?: string }> = ({
  label = "Concept Ad",
}) => {
  return (
    <div
      className="inline-flex items-center gap-2.5 rounded-full border-2 border-inkBlack bg-tealBrand px-5 py-2 shadow-[3px_3px_0px_#111111]"
      style={{
        letterSpacing: "0.06em",
      }}
    >
      <span className="h-2.5 w-2.5 rounded-full border border-inkBlack bg-paperStock" />
      <span className="font-display text-[22px] font-extrabold uppercase tracking-wider text-paperStock">
        {label}
      </span>
    </div>
  );
};

export const ComplianceTag: React.FC<{ label?: string }> = ({
  label = "Concept example. Not a real client.",
}) => {
  return (
    <div className="inline-flex items-center rounded-full border border-paperStock/25 bg-inkBlack/55 px-4 py-1.5 opacity-65 backdrop-blur-sm">
      <span className="font-mono text-[16px] font-medium tracking-wide text-paperStock">
        {label}
      </span>
    </div>
  );
};

export const MadeWithAiBadge: React.FC<{ label?: string }> = ({
  label = "Made with AI",
}) => {
  return (
    <div className="inline-flex items-center gap-2 rounded-full border border-paperStock/30 bg-inkBlack/55 px-4 py-1.5 opacity-60 backdrop-blur-sm">
      <span className="h-1.5 w-1.5 rounded-full bg-tealBrand" />
      <span className="font-mono text-[18px] font-medium tracking-wide text-paperStock">
        {label}
      </span>
    </div>
  );
};

export const Badges: React.FC = () => {
  return (
    <AbsoluteFill className="pointer-events-none z-50">
      {/* Top Corner Tag */}
      <div className="absolute left-10 top-10">
        <ConceptAdBadge />
      </div>

      {/* Bottom Corner Tags */}
      <div className="absolute bottom-10 left-10">
        <ComplianceTag />
      </div>
      <div className="absolute bottom-10 right-10">
        <MadeWithAiBadge />
      </div>
    </AbsoluteFill>
  );
};
