import React, { useState, useEffect } from "react";
import { Search, Filter, Calendar, AlertCircle, ChevronLeft, ChevronRight } from "lucide-react";
import { DataItem } from "../types";
import { DataRow } from "./DataRow";
import { listBlobFilesPaginated, blobToDataItem } from "../utils/listVercelBlob";

interface HistoryTabProps {
  type: "normal" | "anomaly";
}

export const HistoryTab: React.FC<HistoryTabProps> = ({ type }) => {
  const [data, setData] = useState<DataItem[]>([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [cursor, setCursor] = useState<string | undefined>(undefined);
  const [hasMore, setHasMore] = useState(false);
  const [page, setPage] = useState(1);
  const [cursorHistory, setCursorHistory] = useState<string[]>([]); // Stack para navegar hacia atrás
  const pageSize = 20;

  // Fetch data from Vercel Blob
  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      setError(null);

      try {
        // Mapear el tipo a la estructura de Vercel Blob
        const blobType: 'Anomalia' | 'Normal' | 'Piso de ruido' = 
          type === "anomaly" ? "Anomalia" : "Normal";

        const result = await listBlobFilesPaginated(blobType, cursor, pageSize);

        // Transform blob data to DataItem
        const transformedData: DataItem[] = result.items;

        setData(transformedData);
        // El cursor del resultado es para la siguiente página
        setCursor(result.cursor);
        setHasMore(result.hasMore);
      } catch (err) {
        console.error("Error fetching data from Vercel Blob:", err);
        setError(err instanceof Error ? err.message : "Error al obtener datos desde Vercel Blob");
      }

      setLoading(false);
    };

    fetchData();
  }, [type, cursor]);

  // Reset cuando cambia el tipo
  useEffect(() => {
    setCursor(undefined);
    setCursorHistory([]);
    setPage(1);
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
          Mostrando {filteredData.length} de {data.length} registros en esta página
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
        <>
          <div className="space-y-4">
            {filteredData.map((item) => (
              <DataRow key={item.id} item={item} hideConfidence={true} />
            ))}
          </div>

          {/* Paginación */}
          {filteredData.length > 0 && (
            <div className="flex items-center justify-between mt-6 pt-6 border-t">
              <button
                onClick={async () => {
                  if (page > 1 && !loading) {
                    setLoading(true);
                    try {
                      let prevCursor: string | undefined = undefined;
                      let newCursorHistory: string[] = [];
                      
                      if (cursorHistory.length > 0) {
                        // Volver al cursor anterior
                        newCursorHistory = [...cursorHistory];
                        newCursorHistory.pop(); // Remover el último cursor
                        prevCursor = newCursorHistory.length > 0 
                          ? newCursorHistory[newCursorHistory.length - 1] 
                          : undefined;
                        setCursorHistory(newCursorHistory);
                      }
                      
                      // Cargar la página anterior
                      const blobType: 'Anomalia' | 'Normal' | 'Piso de ruido' = 
                        type === "anomaly" ? "Anomalia" : "Normal";
                      const result = await listBlobFilesPaginated(blobType, prevCursor, pageSize);
                      
                      setData(result.items);
                      setCursor(result.cursor);
                      setHasMore(result.hasMore);
                      setPage(page - 1);
                    } catch (err) {
                      console.error("Error cargando página anterior:", err);
                      setError(err instanceof Error ? err.message : "Error al cargar página anterior");
                    }
                    setLoading(false);
                  }
                }}
                disabled={page === 1 || loading}
                className="flex items-center space-x-2 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ChevronLeft className="w-4 h-4" />
                <span>Anterior</span>
              </button>

              <div className="text-sm text-gray-600">
                Página {page}
                {hasMore && <span className="ml-2 text-gray-400">· Más disponible</span>}
              </div>

              <button
                onClick={async () => {
                  if (hasMore && cursor && !loading) {
                    setLoading(true);
                    try {
                      // Guardar el cursor actual en el historial
                      setCursorHistory([...cursorHistory, cursor]);
                      
                      // Cargar la siguiente página usando el cursor actual
                      const blobType: 'Anomalia' | 'Normal' | 'Piso de ruido' = 
                        type === "anomaly" ? "Anomalia" : "Normal";
                      const result = await listBlobFilesPaginated(blobType, cursor, pageSize);
                      
                      setData(result.items);
                      setCursor(result.cursor);
                      setHasMore(result.hasMore);
                      setPage(page + 1);
                    } catch (err) {
                      console.error("Error cargando siguiente página:", err);
                      setError(err instanceof Error ? err.message : "Error al cargar siguiente página");
                    }
                    setLoading(false);
                  }
                }}
                disabled={!hasMore || loading || !cursor}
                className="flex items-center space-x-2 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <span>Siguiente</span>
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
};
