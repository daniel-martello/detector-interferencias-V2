export interface DataItem {
  id: string;
  timestamp: Date;
  type: 'normal' | 'anomaly';
  metadata: {
    sensor: string;
    noiseThreshold: number;
    center: number;
    pressure: number;
    location: string;
    confidence: number;
  };
  imageUrl: string;
  description: string;
}