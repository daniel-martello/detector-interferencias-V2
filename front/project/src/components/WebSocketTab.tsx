import React, { useState, useEffect } from "react";
import { Wifi, WifiOff } from "lucide-react";
import { toast } from "react-toastify";
import { DataItem } from "../types";
import { DataRow } from "./DataRow";
import { uploadImageToVercel } from "../utils/uploadToVercel";
import { supabase } from "../lib/supabaseClient";

export const WebSocketTab: React.FC = () => {
  const [data, setData] = useState<DataItem[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const [newItemId, setNewItemId] = useState<string | null>(null);

  useEffect(() => {
    const ws = new WebSocket("wss://tesis-enacom.onrender.com/ws");

    const interval = setInterval(() => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: "ping" }));
      }
    }, 20000);

    ws.onopen = () => setIsConnected(true);
    ws.onclose = () => setIsConnected(false);
    ws.onerror = () => setIsConnected(false);

    ws.onmessage = async (event) => {
      const msg = JSON.parse(event.data);
      console.log(msg);

      // Construir URL de la imagen desde la referencia
      const imageUrl = `${import.meta.env.VITE_API_URL}/static/live/${msg.png
        .split("/")
        .pop()}`;

      // Subir imagen a Vercel Blob antes de mostrarla
      // Esto se hace de forma asíncrona y no bloquea la UI
      uploadImageToVercel(imageUrl, msg.prediction).catch((error) => {
        console.error("Error en background al subir a Vercel:", error);
      });

      const newItem: DataItem = {
        id: Math.random().toString(36).substr(2, 9),
        timestamp: new Date(msg.timestamp),
        type: msg.prediction,
        metadata: {
          sensor: msg.sensor,
          center: msg.center,
          pressure: 0,
          location: "",
          // Normalizar por si llega en 0-1 o ya en 0-100
          confidence: (() => {
            const c = Number(msg.confidence);
            if (isNaN(c)) return 0;
            const pct = c <= 1 ? c * 100 : c;
            return Math.min(100, Math.max(0, Math.round(pct)));
          })(),
          noiseThreshold: msg.noiseThreshold,
          mode: msg.mode,
          detection_rule: msg.rule,
        },
        imageUrl: imageUrl,
        description: "Datos del sensor en vivo",
      };

      setData((prev) => [newItem, ...prev.slice(0, 19)]);
      setNewItemId(newItem.id);
      setTimeout(() => setNewItemId(null), 3000);
    };

    return () => {
      clearInterval(interval);
      ws.close();
    };
  }, []);

  const handleClassificationStatusChange = async (
    id: string,
    status: "CORRECT" | "INCORRECT"
  ) => {
    const item = data.find((currentItem) => currentItem.id === id);

    if (!item) {
      toast.error("No se encontró la señal seleccionada.");
      return;
    }

    try {
      const { error } = await supabase.from("prediccion").insert({
        date: item.timestamp.toISOString(),
        mode: item.metadata.mode,
        center: String(item.metadata.center),
        manual_qualification: status,
        prediction: item.type,
        sensor: item.metadata.sensor,
        confidence: item.metadata.confidence,
        rule_name: item.detection_rule,
      });

      if (error) {
        throw error;
      }

      if (status === "CORRECT") {
        toast.success("Se marcó la señal como bien clasificada.");
      } else {
        toast.success("Se marcó la señal como mal clasificada.");
      }
    } catch (error) {
      console.error("Error insertando registro en Supabase:", error);
      toast.error("No se pudo guardar la clasificación en Supabase.");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">
            Flujo WebSocket en vivo
          </h2>
          <p className="text-gray-600">
            Datos y análisis del sensor en tiempo real
          </p>
        </div>

        <div
          className={`flex items-center space-x-2 px-4 py-2 rounded-full ${
            isConnected
              ? "bg-green-100 text-green-800 border border-green-200"
              : "bg-red-100 text-red-800 border border-red-200"
          }`}
        >
          {isConnected ? (
            <Wifi className="w-4 h-4" />
          ) : (
            <WifiOff className="w-4 h-4" />
          )}
          <span className="text-sm font-medium">
            {isConnected ? "Conectado" : "Desconectado"}
          </span>
        </div>
      </div>

      {data.length === 0 ? (
        <div className="text-center py-12">
          <div className="animate-spin w-8 h-8 border-2 border-blue-600 border-t-transparent rounded-full mx-auto mb-4"></div>
          <p className="text-gray-500">Esperando datos...</p>
        </div>
      ) : (
        <div className="space-y-4">
          {data.map((item) => (
            <DataRow
              key={item.id}
              item={item}
              isNew={newItemId === item.id}
              onClassificationStatusChange={handleClassificationStatusChange}
            />
          ))}
        </div>
      )}
    </div>
  );
};