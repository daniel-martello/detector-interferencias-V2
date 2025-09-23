import React, { useState } from "react";
import { Send, RotateCcw, CheckCircle, AlertCircle, Wifi } from "lucide-react";

interface DeviceConfig {
  sensorId: string;
  interval: number;
  referenceLevel: number;
  location: string;
  mode: "sma" | "fm";
}

export const ConfigurationTab: React.FC = () => {
  const [config, setConfig] = useState<DeviceConfig>({
    sensorId: "SENSOR_001",
    interval: 30,
    referenceLevel: -30,
    location: "Building A - Floor 1",
    mode: "sma",
  });

  const [isSending, setIsSending] = useState(false);
  const [lastSent, setLastSent] = useState<Date | null>(null);
  const [sendStatus, setSendStatus] = useState<"success" | "error" | null>(
    null
  );
  const [isStarting, setIsStarting] = useState(false);
  const [isStopping, setIsStopping] = useState(false);
  const [deviceStatus, setDeviceStatus] = useState<
    "running" | "stopped" | null
  >(null);

  const handleConfigChange = (key: keyof DeviceConfig, value: any) => {
    setConfig((prev) => ({
      ...prev,
      [key]: value,
    }));
  };

  const handleSendConfig = async () => {
    setIsSending(true);
    setSendStatus(null);

    const payload = {
      ...config,
      referenceLevel:
        config.referenceLevel > 0
          ? -config.referenceLevel
          : config.referenceLevel,
    };

    try {
      // Simulate API call to send configuration
      const response = await fetch(
        `${import.meta.env.VITE_API_URL}/device/config`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(payload),
        }
      );

      if (response.ok) {
        setSendStatus("success");
        setLastSent(new Date());
      } else {
        throw new Error("Failed to send configuration");
      }
    } catch (error) {
      console.error("Error sending configuration:", error);
      setSendStatus("error");
    }

    setIsSending(false);
  };

  const handleStart = async () => {
    setIsStarting(true);

    try {
      const response = await fetch(
        `${import.meta.env.VITE_API_URL}/device/start`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
        }
      );

      if (response.ok) {
        setDeviceStatus("running");
      } else {
        throw new Error("Failed to start device");
      }
    } catch (error) {
      console.error("Error starting device:", error);
    }

    setIsStarting(false);
  };

  const handleStop = async () => {
    setIsStopping(true);

    try {
      const response = await fetch(
        `${import.meta.env.VITE_API_URL}/device/stop`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
        }
      );

      if (response.ok) {
        setDeviceStatus("stopped");
      } else {
        throw new Error("Failed to stop device");
      }
    } catch (error) {
      console.error("Error stopping device:", error);
    }

    setIsStopping(false);
  };

  const handleReset = () => {
    setConfig({
      sensorId: "SENSOR_001",
      interval: 30,
      referenceLevel: -30,
      location: "Building A - Floor 1",
      mode: "sma",
    });
    setSendStatus(null);
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">
          Configuración del dispositivo
        </h2>
        <p className="text-gray-600">
          Configurar parámetros del sensor y opciones de recolección de datos
        </p>
      </div>

      {/* Status Banner */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <div className="flex items-center space-x-3">
          <Wifi className="w-5 h-5 text-blue-600" />
          <div>
            <h3 className="font-medium text-blue-900">
              Estado de conexión del dispositivo
            </h3>
            <p className="text-sm text-blue-700">
              Conectado al dispositivo. Listo para recibir configuración.
            </p>
          </div>
        </div>
      </div>

      {/* Configuration Form */}
      <div className="bg-white rounded-lg border border-gray-200 p-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Basic Settings */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold text-gray-900">
              Ajustes básicos
            </h3>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                ID del sensor
              </label>
              <input
                type="text"
                value={config.sensorId}
                onChange={(e) => handleConfigChange("sensorId", e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Intervalo
              </label>
              <input
                type="number"
                value={config.interval}
                onChange={(e) =>
                  handleConfigChange("interval", parseInt(e.target.value))
                }
                min="100"
                max="10000"
                step="100"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Nivel de referencia
              </label>
              <input
                type="number"
                value={config.referenceLevel}
                onChange={(e) =>
                  handleConfigChange(
                    "referenceLevel",
                    parseFloat(e.target.value)
                  )
                }
                min="-150"
                max="0"
                step="0.1"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Ubicación
              </label>
              <input
                type="text"
                value={config.location}
                onChange={(e) => handleConfigChange("location", e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          </div>

          {/* Advanced Settings */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold text-gray-900">
              Ajustes avanzados
            </h3>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Rango de frecuencia
              </label>
              <select
                value={config.mode}
                onChange={(e) => handleConfigChange("mode", e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="FM">FM</option>
                <option value="SMA">SMA</option>
              </select>
            </div>
          </div>
        </div>

        {/* Status Messages */}
        {sendStatus && (
          <div
            className={`mt-6 p-4 rounded-lg flex items-center space-x-3 ${
              sendStatus === "success"
                ? "bg-green-50 border border-green-200"
                : "bg-red-50 border border-red-200"
            }`}
          >
            {sendStatus === "success" ? (
              <CheckCircle className="w-5 h-5 text-green-600" />
            ) : (
              <AlertCircle className="w-5 h-5 text-red-600" />
            )}
            <div>
              <p
                className={`font-medium ${
                  sendStatus === "success" ? "text-green-900" : "text-red-900"
                }`}
              >
                {sendStatus === "success"
                  ? "¡Configuración enviada correctamente!"
                  : "Error al enviar la configuración"}
              </p>
              {lastSent && sendStatus === "success" && (
                <p className="text-sm text-green-700">
                  Último envío: {lastSent.toLocaleString()}
                </p>
              )}
            </div>
          </div>
        )}

        {/* Action Buttons */}
        <div className="mt-6 flex justify-between items-center">
          <div className="flex items-center space-x-3">
            <button
              onClick={handleStart}
              disabled={isStarting || deviceStatus === "running"}
              className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-colors ${
                deviceStatus === "running"
                  ? "bg-green-100 text-green-800 border border-green-200 cursor-not-allowed"
                  : "bg-green-600 text-white hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed"
              }`}
            >
              <span>{isStarting ? "Empezando..." : "Empezar"}</span>
            </button>

            <button
              onClick={handleStop}
              disabled={isStopping || deviceStatus === "stopped"}
              className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-colors ${
                deviceStatus === "stopped"
                  ? "bg-gray-100 text-gray-800 border border-gray-200 cursor-not-allowed"
                  : "bg-red-600 text-white hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed"
              }`}
            >
              <span>{isStopping ? "Deteniendo..." : "Detener"}</span>
            </button>

            {deviceStatus && (
              <div
                className={`px-3 py-1 rounded-full text-sm font-medium ${
                  deviceStatus === "running"
                    ? "bg-green-100 text-green-800"
                    : "bg-gray-100 text-gray-800"
                }`}
              >
                {deviceStatus === "running"
                  ? "Dispositivo en ejecución"
                  : "Dispositivo detenido"}
              </div>
            )}
          </div>

          <div className="flex space-x-3">
            <button
              onClick={handleReset}
              className="flex items-center space-x-2 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
            >
              <RotateCcw className="w-4 h-4" />
              <span>Reiniciar</span>
            </button>

            <button
              onClick={handleSendConfig}
              disabled={isSending}
              className="flex items-center space-x-2 px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <Send className="w-4 h-4" />
              <span>{isSending ? "Enviando..." : "Enviar configuración"}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Configuration Preview */}
      <div className="bg-gray-50 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Vista previa de la configuración
        </h3>
        <pre className="bg-white p-4 rounded-lg border text-sm overflow-x-auto">
          {JSON.stringify(config, null, 2)}
        </pre>
      </div>
    </div>
  );
};
