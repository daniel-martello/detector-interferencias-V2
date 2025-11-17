import React, { useState } from "react";
import {
  ChevronDown,
  ChevronRight,
  Clock,
  Monitor,
  Wifi,
  CheckCircle2,
  XCircle,
} from "lucide-react";
import { DataItem } from "../types";

interface DataRowProps {
  item: DataItem;
  isNew?: boolean;
  hideConfidence?: boolean; // Para ocultar confianza y calidad en historiales
  onClassificationStatusChange?: (
    id: string,
    status: "CORRECT" | "INCORRECT"
  ) => void;
}

export const DataRow: React.FC<DataRowProps> = ({
  item,
  isNew = false,
  hideConfidence = false,
  onClassificationStatusChange,
}) => {
  const [isExpanded, setIsExpanded] = useState(false);

  const formatTime = (date: Date) => {
    return date.toLocaleTimeString("es-AR", {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false,
    });
  };

  const getTypeColor = (type: string) => {
    // Manejar tanto "anomaly" como "Anomalia"
    const normalizedType = type.toLowerCase();
    if (normalizedType === "anomalia" || normalizedType === "anomaly") {
      return "bg-red-100 text-red-800 border-red-200"; // 🔴 Anomalía
    }
    if (normalizedType === "piso de ruido") {
      return "bg-yellow-100 text-yellow-800 border-yellow-200"; // 🟡 Piso de ruido
    }
    return "bg-green-100 text-green-800 border-green-200"; // 🟢 Normal
  };

  const getTypeIcon = (type: string) => {
    // Manejar tanto "anomaly" como "Anomalia"
    const normalizedType = type.toLowerCase();
    if (normalizedType === "anomalia" || normalizedType === "anomaly") {
      return "⚠️"; // Anomalía
    }
    if (normalizedType === "piso de ruido") {
      return "📉"; // Piso de ruido
    }
    return "✅"; // Normal
  };

  const handleClassificationClick =
    (nextStatus: "CORRECT" | "INCORRECT") =>
    (event: React.MouseEvent<HTMLButtonElement>) => {
      event.stopPropagation();
      if (!onClassificationStatusChange) return;

      onClassificationStatusChange(item.id, nextStatus);
    };

  const classificationEnabled = Boolean(onClassificationStatusChange);

  return (
    <div
      className={`bg-white rounded-lg border transition-all duration-300 hover:shadow-md ${
        isNew ? "ring-2 ring-blue-400 animate-pulse" : ""
      }`}
    >
      <div
        className="p-6 cursor-pointer"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <div className="flex items-center text-gray-500">
              {isExpanded ? (
                <ChevronDown className="w-5 h-5" />
              ) : (
                <ChevronRight className="w-5 h-5" />
              )}
            </div>

            <span
              className={`px-3 py-1 rounded-full text-sm font-medium border ${getTypeColor(
                item.type
              )}`}
            >
              {getTypeIcon(item.type)}{" "}
              {item.type === "anomaly" ? "ANOMALIA" : item.type.toUpperCase()}
            </span>

            <div className="flex items-center text-gray-600 text-sm">
              <Clock className="w-4 h-4 mr-1" />
              {formatTime(item.timestamp)}
            </div>

            <div className="flex items-center text-gray-600 text-sm">
              <Monitor className="w-4 h-4 mr-1" />
              Sensor: <p>{item.metadata.sensor}</p>
            </div>

            <div className="flex items-center text-gray-600 text-sm">
              <Wifi className="w-4 h-4 mr-1" />
              Ruido:  <p>{item.metadata.noiseThreshold} MHz</p>
            </div>
            <div className="flex items-center text-gray-600 text-sm">
              <span className="font-semibold text-gray-800 mr-1">Modo:</span>
              <p className="ml-1 uppercase">{item.metadata.mode}</p>
            </div>
          </div>

          <div className="flex items-center space-x-4">
            {classificationEnabled && (
              <div className="flex items-center space-x-2">
                <button
                  type="button"
                  onClick={handleClassificationClick("CORRECT")}
                  className={`p-1 rounded-full transition-colors bg-green-100 text-green-600 border border-green-200`}
                  title="Marcar como bien clasificado"
                >
                  <CheckCircle2 className="w-5 h-5" />
                </button>
                <button
                  type="button"
                  onClick={handleClassificationClick("INCORRECT")}
                  className={`p-1 rounded-full transition-colors ${"bg-red-100 text-red-600 border border-red-200"}`}
                  title="Marcar como mal clasificado"
                >
                  <XCircle className="w-5 h-5" />
                </button>
              </div>
            )}

            <div className="text-right">
              <div className="text-sm font-medium text-gray-900">
                {item.metadata.sensor}
              </div>
              {!hideConfidence && (
                <div className="text-xs text-gray-500">
                  Confianza: {Math.round(item.metadata.confidence)}%
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="flex items-center text-sm text-gray-600">
            <span>centro: {item.metadata.center}MHz</span>
          </div>
        </div>

        {item.description && (
          <div className="mt-3 text-sm text-gray-700">{item.description}</div>
        )}
      </div>

      {isExpanded && (
        <div className="border-t bg-gray-50 p-6 transition-all duration-300">
          <div className="flex flex-col lg:flex-row gap-6">
            <div className="flex-[2]">
              <img
                src={item.imageUrl}
                alt="Visualización de datos del sensor"
                className="w-full h-64 rounded-lg shadow-sm"
                loading="lazy"
              />
            </div>

            <div className="flex-[1] space-y-3">
              <h3 className="font-semibold text-gray-900">
                Análisis detallado
              </h3>

              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-600">ID:</span>
                  <span className="font-mono text-xs bg-gray-200 px-2 py-1 rounded">
                    {item.id}
                  </span>
                </div>

                <div className="flex justify-between">
                  <span className="text-gray-600">Fecha y hora completas:</span>
                  <span>{item.timestamp.toLocaleString()}</span>
                </div>

                {!hideConfidence && (
                  <div className="flex justify-between">
                    <span className="text-gray-600">Calidad de datos:</span>
                    <span
                      className={`font-medium ${
                        item.metadata.confidence > 80
                          ? "text-green-600"
                          : item.metadata.confidence > 60
                          ? "text-yellow-600"
                          : "text-red-600"
                      }`}
                    >
                      {item.metadata.confidence > 80
                        ? "Excelente"
                        : item.metadata.confidence > 60
                        ? "Buena"
                        : "Baja"}
                    </span>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
