import type { ReactNode } from "react";

type PanelProps = {
  title: string;
  children: ReactNode;
};

/** Minimal shared panel component placeholder for future dashboard UI. */
export function Panel({ title, children }: PanelProps) {
  return (
    <section>
      <h2>{title}</h2>
      {children}
    </section>
  );
}
