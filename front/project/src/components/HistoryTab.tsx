import React, { useEffect, useMemo, useReducer, useRef, useState } from "react";
import {
  Search,
  Filter,
  Calendar,
  AlertCircle,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import { DataItem } from "../types";
import { DataRow } from "./DataRow";
import { listBlobFilesPaginated } from "../utils/listVercelBlob";
import { toast } from "react-toastify";
import { supabase } from "../lib/supabaseClient";

// ===== Tipos auxiliares =====
type BlobType = "Anomalia" | "Normal" | "Piso de ruido";
type HistoryKind = "normal" | "anomaly";

interface FetchResult {
  items: DataItem[];
  cursor?: string;
  hasMore: boolean;
}

// ===== Reducer de estado (única fuente de la verdad) =====
interface State {
  status: "idle" | "loading" | "success" | "error";
  error: string | null;
  items: DataItem[];
  // Paginación basada en cursores: el índice de página = history.length + 1
  history: (string | undefined)[]; // pila con cursores anteriores (uno por página recorrida)
  currentCursor?: string; // cursor usado para el fetch actual
  nextCursor?: string; // cursor para la "siguiente" página
  hasMore: boolean;
}

const initialState: State = {
  status: "idle",
  error: null,
  items: [],
  history: [],
  currentCursor: undefined,
  nextCursor: undefined,
  hasMore: false,
};

// ===== Acciones =====
type Action =
  | { type: "RESET" }
  | { type: "FETCH_START"; cursor?: string }
  | { type: "FETCH_SUCCESS"; payload: FetchResult }
  | { type: "FETCH_ERROR"; error: string }
  | { type: "GO_NEXT" }
  | { type: "GO_PREV" };

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case "RESET":
      return { ...initialState };

    case "FETCH_START":
      return {
        ...state,
        status: "loading",
        error: null,
        currentCursor: action.cursor, // cursor con el que se hace el request
      };

    case "FETCH_SUCCESS": {
      const { items, cursor, hasMore } = action.payload;
      return {
        ...state,
        status: "success",
        items,
        nextCursor: cursor,
        hasMore,
      };
    }

    case "FETCH_ERROR":
      return { ...state, status: "error", error: action.error };

    case "GO_NEXT": {
      if (!state.hasMore || !state.nextCursor) return state;
      return {
        ...state,
        // apilamos el cursor actual para poder volver atrás
        history: [...state.history, state.currentCursor],
        currentCursor: state.nextCursor,
        // nextCursor se vuelve a resolver en el próximo FETCH_SUCCESS
      };
    }

    case "GO_PREV": {
      if (state.history.length === 0) return state;
      const newHistory = [...state.history];
      const prev = newHistory.pop(); // recuperamos el cursor previo
      return {
        ...state,
        history: newHistory,
        currentCursor: prev,
        // nextCursor se vuelve a resolver en el próximo FETCH_SUCCESS
      };
    }

    default:
      return state;
  }
}

// ===== Hook reutilizable: maneja fetch + paginación por cursores =====
function useBlobHistory(kind: HistoryKind, pageSize = 20) {
  const [state, dispatch] = useReducer(reducer, initialState);
  const requestIdRef = useRef(0);

  // Mapear tipo externo a tipo de blob
  const blobType: BlobType = kind === "anomaly" ? "Anomalia" : "Normal";

  // Reset cuando cambia el tipo
  useEffect(() => {
    dispatch({ type: "RESET" });
  }, [blobType]);

  // Efecto de carga (se dispara en RESET y al moverse de página)
  useEffect(() => {
    const reqId = ++requestIdRef.current; // identificar respuesta vigente
    dispatch({ type: "FETCH_START", cursor: state.currentCursor });

    (async () => {
      try {
        const result = await listBlobFilesPaginated(
          blobType,
          state.currentCursor,
          pageSize
        );
        if (reqId !== requestIdRef.current) return; // descartar carreras
        dispatch({
          type: "FETCH_SUCCESS",
          payload: {
            items: result.items as DataItem[],
            cursor: result.cursor,
            hasMore: result.hasMore,
          },
        });
      } catch (err: any) {
        if (reqId !== requestIdRef.current) return;
        dispatch({
          type: "FETCH_ERROR",
          error:
            err instanceof Error
              ? err.message
              : "Error al obtener datos desde Vercel Blob",
        });
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [blobType, state.currentCursor, pageSize]);

  // helpers
  const next = () => dispatch({ type: "GO_NEXT" });
  const prev = () => dispatch({ type: "GO_PREV" });

  const page = state.history.length + 1;
  const canPrev = state.history.length > 0 && state.status !== "loading";
  const canNext =
    state.hasMore && !!state.nextCursor && state.status !== "loading";

  return { state, next, prev, page, canPrev, canNext } as const;
}

// ===== Componente principal =====
interface HistoryTabProps {
  type: HistoryKind;
}

export const HistoryTab: React.FC<HistoryTabProps> = ({ type }) => {
  const { state, next, prev, page, canPrev, canNext } = useBlobHistory(type);
  const [searchTerm, setSearchTerm] = useState("");
  const [debounced, setDebounced] = useState("");

  // Debounce de búsqueda para no re-filtrar en cada tecla
  useEffect(() => {
    const id = setTimeout(
      () => setDebounced(searchTerm.trim().toLowerCase()),
      250
    );
    return () => clearTimeout(id);
  }, [searchTerm]);

  const filteredData = useMemo(() => {
    if (!debounced) return state.items;
    return state.items.filter((item) => {
      const s = item.metadata.sensor?.toLowerCase() ?? "";
      const l = item.metadata.location?.toLowerCase() ?? "";
      const id = item.id?.toLowerCase() ?? "";
      return (
        s.includes(debounced) || l.includes(debounced) || id.includes(debounced)
      );
    });
  }, [state.items, debounced]);

  const title =
    type === "normal" ? "Historial normal" : "Historial de anomalías";
  const subtitle =
    type === "normal"
      ? "Registros históricos de operaciones normales del sensor"
      : "Registros históricos de anomalías detectadas";

  const loading = state.status === "loading" && !state.items.length;

  const handleClassificationStatusChange = async (
    id: string,
    status: "CORRECT" | "INCORRECT"
  ) => {
    const item = state.items.find((currentItem) => currentItem.id === id);

    if (!item) {
      toast.error("No se encontró la señal seleccionada.");
      return;
    }

    try {
      const { error } = await supabase.from("prediccion").insert({
        date: item.timestamp.toISOString(),
        mode: item.type,
        center: String(item.metadata.center),
        manual_qualification: status,
        prediction: item.type,
        sensor: item.metadata.sensor,
        confidence: item.metadata.confidence,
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
      ) : state.status === "error" ? (
        <div className="text-center py-12">
          <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">
            Error al cargar los datos
          </h3>
          <p className="text-gray-500 mb-4">{state.error}</p>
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
            {debounced
              ? "No se encontraron registros que coincidan con tu búsqueda."
              : "No hay datos disponibles."}
          </p>
        </div>
      ) : (
        <>
          <div className="space-y-4">
            {filteredData.map((item) => (
              <DataRow
                key={item.id}
                item={item}
                hideConfidence={true}
                onClassificationStatusChange={handleClassificationStatusChange}
              />
            ))}
          </div>

          {/* Paginación */}
          <div className="flex items-center justify-between mt-6 pt-6 border-t">
            <button
              onClick={prev}
              disabled={!canPrev}
              className="flex items-center space-x-2 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <ChevronLeft className="w-4 h-4" />
              <span>Anterior</span>
            </button>

            <div className="text-sm text-gray-600">
              Página {page}
              {state.hasMore && (
                <span className="ml-2 text-gray-400">· Más disponible</span>
              )}
            </div>

            <button
              onClick={next}
              disabled={!canNext}
              className="flex items-center space-x-2 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <span>Siguiente</span>
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </>
      )}
    </div>
  );
};
