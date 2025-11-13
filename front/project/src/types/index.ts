export interface DataItem {
  id: string;
  timestamp: Date;
  type: "normal" | "anomaly";
  metadata: {
    sensor: string;
    center: number;
    pressure: number;
    location: string;
    confidence: number;
  };
  imageUrl: string;
  description: string;
}
