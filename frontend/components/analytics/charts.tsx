'use client';
// Step 4: Analytics charts. Built on shadcn's ChartContainer (recharts).
// Colors follow the dataviz reference palette: one blue for single-series magnitude,
// blue <-> gray <-> red for sentiment polarity. One y-axis per chart, never two.

import { Bar, BarChart, CartesianGrid, Cell, LabelList, Line, LineChart, ReferenceLine, XAxis, YAxis } from 'recharts';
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
const scoreConfig = { score: { label: 'Mean score', theme: BLUE } } satisfies ChartConfig;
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
  const data = rows.map((r) => ({ ...r, share: total ? `${r.count}\u00a0·\u00a0${Math.round((r.count / total) * 100)}%` : '0' }));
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
          <YAxis allowDecimals={false} tickLine={false} axisLine={false} width={40} />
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
            <YAxis domain={[0, 'auto']} allowDecimals={false} tickLine={false} axisLine={false} width={40} />
            <ChartTooltip content={<ChartTooltipContent />} />
            <Line dataKey="count" stroke="var(--color-count)" strokeWidth={2} dot={rows.length <= 31 && { r: 4 }} activeDot={{ r: 5 }} />
          </LineChart>
        </ChartContainer>
        <p className="text-xs text-muted-foreground">Average rating (1–5)</p>
        <ChartContainer config={avgConfig} className="h-28 w-full">
          <LineChart data={rows} margin={{ left: 4, right: 12, top: 6 }}>
            <CartesianGrid vertical={false} strokeDasharray="3 3" />
            <XAxis dataKey="date" tickLine={false} axisLine={false} tickFormatter={(d: string) => d.slice(5)} />
            <YAxis domain={[1, 5]} ticks={[1, 3, 5]} tickLine={false} axisLine={false} width={40} />
            <ChartTooltip content={<ChartTooltipContent />} />
            <Line dataKey="avg" stroke="var(--color-avg)" strokeWidth={2} dot={rows.length <= 31 && { r: 4 }} activeDot={{ r: 5 }} />
          </LineChart>
        </ChartContainer>
      </div>
    </ChartCard>
  );
}

/** Mean sentiment score per week, from -1 (negative) to 1 (positive). */
export function WeeklySentimentChart({ rows }: { rows: { week: string; score: number }[] }) {
  return (
    <ChartCard title="Weekly sentiment" description="Mean score of analyzed reviews, from −1 (negative) to 1 (positive)">
      <ChartContainer config={scoreConfig} className="h-56 w-full">
        <LineChart data={rows} margin={{ left: 4, right: 16, top: 8 }}>
          <CartesianGrid vertical={false} strokeDasharray="3 3" />
          <XAxis dataKey="week" tickLine={false} axisLine={false} tickFormatter={(d: string) => d.slice(5)} />
          <YAxis domain={[-1, 1]} ticks={[-1, -0.5, 0, 0.5, 1]} tickLine={false} axisLine={false} width={36} />
          <ReferenceLine y={0} stroke="currentColor" strokeOpacity={0.4} />
          <ChartTooltip content={<ChartTooltipContent labelFormatter={(d) => `Week of ${d}`} />} />
          <Line dataKey="score" stroke="var(--color-score)" strokeWidth={2} dot={rows.length <= 31 && { r: 4 }} activeDot={{ r: 5 }} />
        </LineChart>
      </ChartContainer>
    </ChartCard>
  );
}

/** Average rating of the newest app versions. */
export function VersionChart({ rows, total }: { rows: { label: string; avg: number }[]; total: number }) {
  return (
    <ChartCard
      title="Rating by app version"
      description={rows.length < total ? `Average stars, newest ${rows.length} of ${total} versions` : 'Average stars of analyzed reviews'}
    >
      <ChartContainer config={avgConfig} className="w-full" style={{ aspectRatio: 'auto', height: Math.max(120, rows.length * 28 + 40) }}>
        <BarChart data={rows} layout="vertical" margin={{ left: 8, right: 32 }} barCategoryGap={6}>
          <CartesianGrid horizontal={false} strokeDasharray="3 3" />
          <XAxis type="number" domain={[0, 5]} ticks={[0, 1, 2, 3, 4, 5]} tickLine={false} axisLine={false} />
          <YAxis type="category" dataKey="label" width={90} interval={0} tickLine={false} axisLine={false} />
          <ChartTooltip cursor={{ fillOpacity: 0.06 }} content={<ChartTooltipContent />} />
          <Bar dataKey="avg" fill="var(--color-avg)" radius={[0, 4, 4, 0]} maxBarSize={24}>
            <LabelList dataKey="avg" position="right" className="fill-foreground" fontSize={12} />
          </Bar>
        </BarChart>
      </ChartContainer>
    </ChartCard>
  );
}

/** The most frequent problems in the selected dates. */
export function TopProblems({ rows }: { rows: { id: number; title: string; review_count: number }[] }) {
  return (
    <ChartCard title="Top recurring problems" description="Largest groups of related reviews">
      {rows.length === 0 ? (
        <p className="text-sm text-muted-foreground">No recurring problem in this period.</p>
      ) : (
        <ol className="space-y-3">
          {rows.map((r, i) => (
            <li key={r.id} className="flex items-baseline gap-3 text-sm">
              <span className="w-4 shrink-0 tabular-nums text-muted-foreground">{i + 1}</span>
              <span className="min-w-0 flex-1 break-words font-medium">{r.title}</span>
              <span className="shrink-0 tabular-nums text-muted-foreground">{r.review_count} reviews</span>
            </li>
          ))}
        </ol>
      )}
    </ChartCard>
  );
}
