"use client";

import {
  BarChart, Bar, LineChart, Line, PieChart, Pie, Cell, ScatterChart, Scatter,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar,
} from "recharts";

const COLORS = ["#0d9488", "#0f766e", "#14b8a6", "#115e59", "#2dd4bf", "#134e4a", "#5eead4", "#0c4a6e", "#0891b2", "#06b6d4", "#0e7490", "#22d3ee", "#155e75", "#67e8f9", "#164e63", "#0d9488", "#0f766e", "#14b8a6", "#115e59", "#2dd4bf"];

interface ChartWrapperProps {
  data: Record<string, any>[];
  xKey: string;
  yKeys: { key: string; name: string; color?: string }[];
  height?: number;
}

export function ChartBar({ data, xKey, yKeys, height = 400 }: ChartWrapperProps) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 5, right: 20, left: 20, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey={xKey} tick={{ fontSize: 12 }} angle={-30} textAnchor="end" height={60} />
        <YAxis tick={{ fontSize: 12 }} />
        <Tooltip />
        <Legend />
        {yKeys.map((yk, i) => (
          <Bar key={yk.key} dataKey={yk.key} name={yk.name} fill={yk.color || COLORS[i % COLORS.length]} radius={[4, 4, 0, 0]} />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}

export function ChartLine({ data, xKey, yKeys, height = 400 }: ChartWrapperProps) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 5, right: 20, left: 20, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey={xKey} tick={{ fontSize: 12 }} />
        <YAxis tick={{ fontSize: 12 }} />
        <Tooltip />
        <Legend />
        {yKeys.map((yk, i) => (
          <Line key={yk.key} type="monotone" dataKey={yk.key} name={yk.name} stroke={yk.color || COLORS[i % COLORS.length]} strokeWidth={2} dot={{ r: 3 }} />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}

interface PieDataItem {
  name: string;
  value: number;
  color?: string;
}

export function ChartPie({ data, height = 400 }: { data: PieDataItem[]; height?: number }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={Math.min(height, 180)} label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`} labelLine>
          {data.map((entry, i) => (
            <Cell key={i} fill={entry.color || COLORS[i % COLORS.length]} />
          ))}
        </Pie>
        <Tooltip />
        <Legend />
      </PieChart>
    </ResponsiveContainer>
  );
}

interface ScatterDataItem {
  x: number;
  y: number;
  z?: number;
  name?: string;
}

export function ChartScatter({ data, xLabel = "X", yLabel = "Y", height = 400 }: { data: ScatterDataItem[]; xLabel?: string; yLabel?: string; height?: number }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ScatterChart margin={{ top: 5, right: 20, left: 20, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis type="number" dataKey="x" name={xLabel} tick={{ fontSize: 12 }} />
        <YAxis type="number" dataKey="y" name={yLabel} tick={{ fontSize: 12 }} />
        <Tooltip cursor={{ strokeDasharray: "3 3" }} />
        <Scatter data={data} fill="#0d9488" />
      </ScatterChart>
    </ResponsiveContainer>
  );
}
