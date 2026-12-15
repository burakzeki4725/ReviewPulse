'use client';
// Step 4: Analytics charts. Built on shadcn's ChartContainer (recharts).
// Colors follow the dataviz reference palette: one blue for single-series magnitude,
// blue <-> gray <-> red for sentiment polarity. One y-axis per chart, never two.

import { Bar, BarChart, CartesianGrid, Cell, LabelList, Line, LineChart, XAxis, YAxis } from 'recharts';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { ChartContainer, ChartTooltip, ChartTooltipContent, type ChartConfig } from '@/components/ui/chart';
import type { Sentiment } from '@/lib/types';

const BLUE = { light: '#257de0', dark: '#338ced' };
const SENTIMENT_COLOR: Record<Sentiment, { light: string; dark: string }> = {
  Positive: { light: '#257de0', dark: '#338ced' },
  Neutral: { light: '#a3a3a3', dark: '#6b6b6b' },
  Negative: { light: '#ec4647', dark: '#eb6263' },
};

const countConfig = { count: { label: 'Reviews', theme: BLUE } } satisfies ChartConfig;
const avgConfig = { avg: { label: 'Average rating', theme: BLUE } } satisfies ChartConfig;
const sentimentConfig = {
  count: { label: 'Reviews' },
  Positive: { label: 'Positive', theme: SENTIMENT_COLOR.Positive },
  Neutral: { label: 'Neutral', theme: SENTIMENT_COLOR.Neutral },
  Negative: { label: 'Negative', theme: SENTIMENT_COLOR.Negative },
} satisfies ChartConfig;

type Row = { label: string; count: number };

function ChartCard({ title, description, children }: { title: string; description: string; children: React.ReactNode }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  );
}

/** Horizontal bars, one series. Used for categories. */
export function CategoryChart({ rows }: { rows: Row[] }) {
  return (
    <ChartCard title="Category" description="Current analyses per category">
      <ChartContainer config={countConfig} className="h-56 w-full">
        <BarChart data={rows} layout="vertical" margin={{ left: 8, right: 32 }} barCategoryGap={6}>
          <CartesianGrid horizontal={false} strokeDasharray="3 3" />
          <XAxis type="number" allowDecimals={false} tickLine={false} axisLine={false} />
          <YAxis type="category" dataKey="label" width={130} tickLine={false} axisLine={false} />
          <ChartTooltip cursor={{ fillOpacity: 0.06 }} content={<ChartTooltipContent hideLabel={false} />} />
          <Bar dataKey="count" fill="var(--color-count)" radius={[0, 4, 4, 0]}>
            <LabelList dataKey="count" position="right" className="fill-foreground" fontSize={12} />
          </Bar>
        </BarChart>
      </ChartContainer>
    </ChartCard>
  );
}

/** Polarity: blue / gray / red bars, each labelled with its count and share. */
export function SentimentChart({ rows }: { rows: Row[] }) {
  const total = rows.reduce((s, r) => s + r.count, 0);
  const data = rows.map((r) => ({ ...r, share: total ? `${r.count} · ${Math.round((r.count / total) * 100)}%` : '0' }));
  return (
    <ChartCard title="Sentiment" description="Share of current analyses">
      <ChartContainer config={sentimentConfig} className="h-56 w-full">
        <BarChart data={data} layout="vertical" margin={{ left: 8, right: 64 }} barCategoryGap={10}>
          <CartesianGrid horizontal={false} strokeDasharray="3 3" />
          <XAxis type="number" allowDecimals={false} tickLine={false} axisLine={false} />
          <YAxis type="category" dataKey="label" width={80} tickLine={false} axisLine={false} />
          <ChartTooltip cursor={{ fillOpacity: 0.06 }} content={<ChartTooltipContent hideLabel={false} />} />
          <Bar dataKey="count" radius={[0, 4, 4, 0]}>
            {data.map((r) => (
              <Cell key={r.label} fill={`var(--color-${r.label})`} />
            ))}
            <LabelList dataKey="share" position="right" className="fill-foreground" fontSize={12} />
          </Bar>
        </BarChart>
      </ChartContainer>
    </ChartCard>
  );
}

/** 1–5 star histogram over all reviews (does not need analysis). */
export function RatingChart({ rows }: { rows: Row[] }) {
  return (
    <ChartCard title="Rating distribution" description="All reviews by star rating">
      <ChartContainer config={countConfig} className="h-56 w-full">
        <BarChart data={rows} margin={{ top: 20 }} barCategoryGap={8}>
          <CartesianGrid vertical={false} strokeDasharray="3 3" />
          <XAxis dataKey="label" tickLine={false} axisLine={false} />
          <YAxis allowDecimals={false} tickLine={false} axisLine={false} width={28} />
          <ChartTooltip cursor={{ fillOpacity: 0.06 }} content={<ChartTooltipContent />} />
          <Bar dataKey="count" fill="var(--color-count)" radius={[4, 4, 0, 0]}>
            <LabelList dataKey="count" position="top" className="fill-foreground" fontSize={12} />
          </Bar>
        </BarChart>
      </ChartContainer>
    </ChartCard>
  );
}

/** Two small line charts sharing the date axis (small multiples instead of a dual axis). */
export function TrendChart({ rows }: { rows: { date: string; count: number; avg: number }[] }) {
  return (
    <ChartCard title="Daily trend" description="Reviews per day and their average rating">
      <div className="space-y-2">
        <p className="text-xs text-muted-foreground">Reviews per day</p>
        <ChartContainer config={countConfig} className="h-28 w-full">
          <LineChart data={rows} margin={{ left: 4, right: 12, top: 6 }}>
            <CartesianGrid vertical={false} strokeDasharray="3 3" />
            <XAxis dataKey="date" tickLine={false} axisLine={false} tickFormatter={(d: string) => d.slice(5)} hide />
            <YAxis domain={[0, 'auto']} allowDecimals={false} tickLine={false} axisLine={false} width={28} />
            <ChartTooltip content={<ChartTooltipContent />} />
            <Line dataKey="count" stroke="var(--color-count)" strokeWidth={2} dot={{ r: 4 }} activeDot={{ r: 5 }} />
          </LineChart>
        </ChartContainer>
        <p className="text-xs text-muted-foreground">Average rating (1–5)</p>
        <ChartContainer config={avgConfig} className="h-28 w-full">
          <LineChart data={rows} margin={{ left: 4, right: 12, top: 6 }}>
            <CartesianGrid vertical={false} strokeDasharray="3 3" />
            <XAxis dataKey="date" tickLine={false} axisLine={false} tickFormatter={(d: string) => d.slice(5)} />
            <YAxis domain={[1, 5]} ticks={[1, 3, 5]} tickLine={false} axisLine={false} width={28} />
            <ChartTooltip content={<ChartTooltipContent />} />
            <Line dataKey="avg" stroke="var(--color-avg)" strokeWidth={2} dot={{ r: 4 }} activeDot={{ r: 5 }} />
          </LineChart>
        </ChartContainer>
      </div>
    </ChartCard>
  );
}
