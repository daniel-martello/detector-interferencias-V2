import React, { useState } from "react";
import { ChevronDown, ChevronRight, Image as ImageIcon } from "lucide-react";
import { ImageData } from "../types";

interface ImageRowProps {
  data: ImageData;
}

export const ImageRow: React.FC<ImageRowProps> = ({ data }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const [imageError, setImageError] = useState(false);

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleString();
  };

  const formatFileSize = (bytes?: number) => {
    if (!bytes) return "Desconocido";
    const kb = bytes / 1024;
    if (kb < 1024) return `${kb.toFixed(1)} KB`;
    return `${(kb / 1024).toFixed(1)} MB`;
  };

  return (
    <div className="border border-gray-200 rounded-lg mb-2 overflow-hidden">
      {/* Collapsed Row */}
      <div
        className="p-4 bg-white hover:bg-gray-50 cursor-pointer flex items-center justify-between"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <div className="flex items-center space-x-4 flex-1">
          <div className="flex items-center">
            {isExpanded ? (
              <ChevronDown className="w-5 h-5 text-gray-500" />
            ) : (
              <ChevronRight className="w-5 h-5 text-gray-500" />
            )}
          </div>

          <div className="flex-1 grid grid-cols-1 md:grid-cols-4 gap-4">
            <div>
              <p className="font-medium text-gray-900">
                {data.metadata.filename}
              </p>
              <p className="text-sm text-gray-500">
                {formatTimestamp(data.metadata.timestamp)}
              </p>
            </div>

            <div>
              <span
                className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                  data.metadata.classification === "normal"
                    ? "bg-green-100 text-green-800"
                    : "bg-red-100 text-red-800"
                }`}
              >
                {data.metadata.classification}
              </span>
            </div>

            <div>
              {data.metadata.confidence && (
                <p className="text-sm text-gray-600">
                  Confidence: {(data.metadata.confidence * 100).toFixed(1)}%
                </p>
              )}
            </div>

            <div>
              <p className="text-sm text-gray-600">
                Size: {formatFileSize(data.metadata.fileSize)}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Expanded Content */}
      {isExpanded && (
        <div className="border-t border-gray-200 bg-gray-50 p-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Image */}
            <div className="space-y-4">
              <h3 className="text-lg font-semibold text-gray-900">Imagen</h3>
              <div className="bg-white rounded-lg p-4 border">
                {!imageError ? (
                  <img
                    src={data.image}
                    alt={data.metadata.filename}
                    className="w-full h-auto max-h-96 object-contain rounded"
                    onError={() => setImageError(true)}
                  />
                ) : (
                  <div className="flex items-center justify-center h-48 bg-gray-100 rounded">
                    <div className="text-center">
                      <ImageIcon className="w-12 h-12 text-gray-400 mx-auto mb-2" />
                      <p className="text-gray-500">Error al cargar la imagen</p>
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Metadata */}
            <div className="space-y-4">
              <h3 className="text-lg font-semibold text-gray-900">Metadatos</h3>
              <div className="bg-white rounded-lg border overflow-hidden">
                <table className="w-full">
                  <tbody className="divide-y divide-gray-200">
                    <tr>
                      <td className="px-4 py-3 text-sm font-medium text-gray-900 bg-gray-50">
                        ID
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-600">
                        {data.id}
                      </td>
                    </tr>
                    <tr>
                      <td className="px-4 py-3 text-sm font-medium text-gray-900 bg-gray-50">
                        Fecha y hora
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-600">
                        {formatTimestamp(data.metadata.timestamp)}
                      </td>
                    </tr>
                    <tr>
                      <td className="px-4 py-3 text-sm font-medium text-gray-900 bg-gray-50">
                        Nombre de archivo
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-600">
                        {data.metadata.filename}
                      </td>
                    </tr>
                    <tr>
                      <td className="px-4 py-3 text-sm font-medium text-gray-900 bg-gray-50">
                        Tamaño de archivo
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-600">
                        {formatFileSize(data.metadata.fileSize)}
                      </td>
                    </tr>
                    {data.metadata.type && (
                      <tr>
                        <td className="px-4 py-3 text-sm font-medium text-gray-900 bg-gray-50">
                          Tipo
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-600">
                          {data.metadata.type}
                        </td>
                      </tr>
                    )}
                    <tr>
                      <td className="px-4 py-3 text-sm font-medium text-gray-900 bg-gray-50">
                        Clasificación
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-600">
                        <span
                          className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                            data.metadata.classification === "normal"
                              ? "bg-green-100 text-green-800"
                              : "bg-red-100 text-red-800"
                          }`}
                        >
                          {data.metadata.classification}
                        </span>
                      </td>
                    </tr>
                    {data.metadata.confidence && (
                      <tr>
                        <td className="px-4 py-3 text-sm font-medium text-gray-900 bg-gray-50">
                          Confianza
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-600">
                          {(data.metadata.confidence * 100).toFixed(1)}%
                        </td>
                      </tr>
                    )}
                    {/* Additional metadata fields */}
                    {Object.entries(data.metadata).map(([key, value]) => {
                      if (
                        [
                          "timestamp",
                          "filename",
                          "fileSize",
                          "type",
                          "classification",
                          "confidence",
                        ].includes(key)
                      ) {
                        return null;
                      }
                      return (
                        <tr key={key}>
                          <td className="px-4 py-3 text-sm font-medium text-gray-900 bg-gray-50 capitalize">
                            {key.replace(/([A-Z])/g, " $1").trim()}
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-600">
                            {typeof value === "object"
                              ? JSON.stringify(value)
                              : String(value)}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
