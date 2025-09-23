import React, { useState, useEffect } from "react";
import { Search, Filter, Calendar, AlertCircle } from "lucide-react";
import { DataItem } from "../types";
import { DataRow } from "./DataRow";

interface HistoryTabProps {
  type: "normal" | "anomaly";
}

export const HistoryTab: React.FC<HistoryTabProps> = ({ type }) => {
  const [data, setData] = useState<DataItem[]>([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Fetch data_classes from API
  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      setError(null);

      try {
        const endpoint =
          type === "normal"
            ? `${import.meta.env.VITE_API_URL}/history/plots`
            : `${import.meta.env.VITE_API_URL}/history/anomalies`;

        const response = await fetch(endpoint);

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }

        const apiData = await response.json();

        // Transform API data_classes to match our DataItem interface
        const transformedData: DataItem[] = apiData.map((item: any) => ({
          id: Math.random().toString(36).substr(2, 9),
          timestamp: new Date(item.timestamp),
          type: item.mode,
          metadata: {
            sensor: "Unknown Sensor",
            center: 0,
            pressure: 0,
            location: "Unknown Location",
            confidence: 0.5,
          },
          imageUrl: `${import.meta.env.VITE_API_URL}/${item.file.replaceAll(
            "\\",
            "/"
          )}`,
          description:
            item.mode === "anomaly"
              ? "Historical anomaly detected and archived"
              : "Normal operation data_classes archived for reference",
        }));

        // Sort by timestamp (newest first)
        transformedData.sort(
          (a, b) => b.timestamp.getTime() - a.timestamp.getTime()
        );

        setData(transformedData);
      } catch (err) {
        console.error("Error fetching data_classes:", err);
        setError(err instanceof Error ? err.message : "Error al obtener datos");
      }

      setLoading(false);
    };

    fetchData();
  }, [type]);

  const filteredData = data.filter(
    (item) =>
      item.metadata.sensor.toLowerCase().includes(searchTerm.toLowerCase()) ||
      item.metadata.location.toLowerCase().includes(searchTerm.toLowerCase()) ||
      item.id.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const title =
    type === "normal" ? "Historial normal" : "Historial de anomalías";
  const subtitle =
    type === "normal"
      ? "Registros históricos de operaciones normales del sensor"
      : "Registros históricos de anomalías detectadas";

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">{title}</h2>
        <p className="text-gray-600">{subtitle}</p>
      </div>

      <div className="flex flex-col sm:flex-row gap-4">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-3 w-4 h-4 text-gray-400" />
          <input
            type="text"
            placeholder="Buscar por sensor, ubicación o ID..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          />
        </div>

        <div className="flex gap-2">
          <button className="flex items-center space-x-2 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors">
            <Filter className="w-4 h-4" />
            <span>Filtrar</span>
          </button>

          <button className="flex items-center space-x-2 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors">
            <Calendar className="w-4 h-4" />
            <span>Rango de fechas</span>
          </button>
        </div>
      </div>

      <div className="flex items-center justify-between">
        <p className="text-sm text-gray-600">
          Mostrando {filteredData.length} de {data.length} registros
        </p>

        <div
          className={`px-3 py-1 rounded-full text-xs font-medium ${
            type === "anomaly"
              ? "bg-red-100 text-red-800"
              : "bg-green-100 text-green-800"
          }`}
        >
          {type.toUpperCase()} DATA
        </div>
      </div>

      {loading ? (
        <div className="text-center py-12">
          <div className="animate-spin w-8 h-8 border-2 border-blue-600 border-t-transparent rounded-full mx-auto mb-4"></div>
          <p className="text-gray-500">Cargando datos históricos...</p>
        </div>
      ) : error ? (
        <div className="text-center py-12">
          <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">
            Error al cargar los datos
          </h3>
          <p className="text-gray-500 mb-4">{error}</p>
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            Reintentar
          </button>
        </div>
      ) : filteredData.length === 0 ? (
        <div className="text-center py-12">
          <p className="text-gray-500">
            {searchTerm
              ? "No se encontraron registros que coincidan con tu búsqueda."
              : "No hay datos disponibles."}
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredData.map((item) => (
            <DataRow key={item.id} item={item} />
          ))}
        </div>
      )}
    </div>
  );
};
