import { Card, CardContent } from '@/components/ui/card';

export function SummaryCards({ items }: { items: { label: string; value: string | number }[] }) {
  return (
    <dl className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      {items.map(({ label, value }) => (
        <Card key={label} className="py-4">
          <CardContent className="px-4">
            <dt className="text-sm text-muted-foreground">{label}</dt>
            <dd className="mt-1 text-2xl font-semibold tabular-nums">{value}</dd>
          </CardContent>
        </Card>
      ))}
    </dl>
  );
}
