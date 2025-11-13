import React, { useState, useEffect } from "react";
import {
  Send,
  RotateCcw,
  CheckCircle,
  AlertCircle,
  Wifi,
  X,
  RefreshCw,
} from "lucide-react";

interface DeviceConfig {
  interval: number;
  referenceLevel: number;
  location: string;
  mode: "SMA" | "FM" | "FM_250_KHz";
  selectedCenters: [string, number][];
}

// Removed predefined options; centers are now entered manually

export const ConfigurationTab: React.FC = () => {
  const [config, setConfig] = useState<DeviceConfig>({
    interval: 30,
    referenceLevel: -30,
    location: "Building A - Floor 1",
    mode: "SMA",
    selectedCenters: [],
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
  const [startStatus, setStartStatus] = useState<
    "configuring" | "starting" | "success" | "error" | null
  >(null);
  const [centerInput, setCenterInput] = useState("");
  const [thresholdInput, setThresholdInput] = useState("");
  const [centerError, setCenterError] = useState<string | null>(null);
  const [sensors, setSensors] = useState<any[]>([]);
  const [isLoadingSensors, setIsLoadingSensors] = useState(false);
  const [selectedSensors, setSelectedSensors] = useState<string[]>([]);

  const handleConfigChange = (key: keyof DeviceConfig, value: any) => {
    setConfig((prev) => ({
      ...prev,
      [key]: value,
    }));
  };

  const fetchSensors = async () => {
    setIsLoadingSensors(true);
    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL}/sensors`);
      if (response.ok) {
        const data = await response.json();
        setSensors(data);
      } else {
        console.error("Error fetching sensors:", response.statusText);
      }
    } catch (error) {
      console.error("Error fetching sensors:", error);
    } finally {
      setIsLoadingSensors(false);
    }
  };

  useEffect(() => {
    fetchSensors();
  }, []);

  const handleSensorSelection = (sensorId: string) => {
    if (sensorId === "todos") {
      // Si selecciona "Todos", seleccionar todos los sensores disponibles
      const allSensorIds = sensors.map(
        (sensor) => sensor.id || `sensor_${sensors.indexOf(sensor)}`
      );
      setSelectedSensors(allSensorIds);
    } else {
      // Toggle individual sensor
      setSelectedSensors((prev) => {
        if (prev.includes(sensorId)) {
          return prev.filter((id) => id !== sensorId);
        } else {
          return [...prev, sensorId];
        }
      });
    }
  };

  const isSensorSelected = (sensorId: string) => {
    return selectedSensors.includes(sensorId);
  };

  const isAllSelected = () => {
    const allSensorIds = sensors.map(
      (sensor) => sensor.id || `sensor_${sensors.indexOf(sensor)}`
    );
    return (
      allSensorIds.length > 0 &&
      allSensorIds.every((id) => selectedSensors.includes(id))
    );
  };

  const handleRemoveCenter = (frequency: string) => {
    setConfig((prev) => ({
      ...prev,
      selectedCenters: prev.selectedCenters.filter(([f]) => f !== frequency),
    }));
  };

  // Validate and add center helpers
  const getCurrentRange = () =>
    config.mode === "FM" || config.mode === "FM_250_KHz"
      ? [88, 108]
      : [118, 137];

  const tryAddCenter = () => {
    const normalized = centerInput.trim().replace(/,/g, ".");
    // Accept inputs like "88", "88.5", "88MHz", "88.5 MHz"
    const match = normalized.match(/^(\d+(?:\.\d+)?)\s*(?:mhz)?$/i);
    if (!match) {
      setCenterError("Formato inválido. Use números y punto para decimales.");
      return;
    }
    const valueNum = parseFloat(match[1]);
    const [min, max] = getCurrentRange();
    if (Number.isNaN(valueNum) || valueNum < min || valueNum > max) {
      setCenterError(`Fuera de rango. ${config.mode} [${min}; ${max}] MHz`);
      return;
    }
    const valueStr = match[1];
    const thresholdNum = parseFloat(thresholdInput);
    if (Number.isNaN(thresholdNum) || thresholdNum >= 0) {
      setCenterError("El umbral debe ser un número negativo (ej. -60).");
      return;
    }

    const formatted = `${valueStr} MHz`;
    setCenterError(null);
    setConfig((prev) => ({
      ...prev,
      selectedCenters: [...prev.selectedCenters, [formatted, thresholdNum]],
    }));

    setCenterInput("");
    setThresholdInput("");
  };

  const handleModeChange = (mode: "SMA" | "FM" | "FM_250_KHz") => {
    setConfig((prev) => ({
      ...prev,
      mode,
      selectedCenters: [], // Clear selected centers when mode changes
    }));
    setCenterInput("");
    setCenterError(null);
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
      selectedSensors: selectedSensors,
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
    setStartStatus("configuring");
    setSendStatus(null);

    try {
      // First, send the configuration
      const payload = {
        ...config,
        referenceLevel:
          config.referenceLevel > 0
            ? -config.referenceLevel
            : config.referenceLevel,
        selectedSensors: selectedSensors,
      };

      const configResponse = await fetch(
        `${import.meta.env.VITE_API_URL}/device/config`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(payload),
        }
      );

      if (!configResponse.ok) {
        throw new Error("Failed to send configuration");
      }

      setSendStatus("success");
      setLastSent(new Date());
      setStartStatus("starting");

      // Then, start the device
      const startResponse = await fetch(
        `${import.meta.env.VITE_API_URL}/device/start`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ selectedSensors: selectedSensors }),
        }
      );

      if (startResponse.ok) {
        setDeviceStatus("running");
        setStartStatus("success");
      } else {
        throw new Error("Failed to start device");
      }
    } catch (error) {
      console.error("Error in start process:", error);
      setStartStatus("error");
      setSendStatus("error");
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
          body: JSON.stringify({ selectedSensors: selectedSensors }),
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
      interval: 30,
      referenceLevel: -30,
      location: "Building A - Floor 1",
      mode: "SMA",
      selectedCenters: [],
    });
    setSendStatus(null);
    setStartStatus(null);
    setSelectedSensors([]);
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">
          Configuración del dispositivo
        </h2>
        <p className="text-gray-600">
          Configurar parámetros del sensor y opciones de recolección de datos.
          Al hacer clic en "Empezar" se enviará la configuración y se iniciará
          el dispositivo automáticamente.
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
                Intervalo(Segundos)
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
                Nivel de referencia(dBm)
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

            <div>
              <div className="flex items-center justify-between mb-2">
                <label className="block text-sm font-medium text-gray-700">
                  Sensores a configurar
                </label>
                <button
                  onClick={fetchSensors}
                  disabled={isLoadingSensors}
                  className="flex items-center space-x-1 px-2 py-1 text-xs bg-gray-100 text-gray-700 rounded hover:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  <RefreshCw
                    className={`w-3 h-3 ${
                      isLoadingSensors ? "animate-spin" : ""
                    }`}
                  />
                  <span>Actualizar</span>
                </button>
              </div>

              {isLoadingSensors ? (
                <div className="flex items-center justify-center py-4">
                  <div className="w-4 h-4 border-2 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
                  <span className="ml-2 text-sm text-gray-600">
                    Cargando...
                  </span>
                </div>
              ) : (
                <div className="space-y-2 max-h-48 overflow-y-auto border border-gray-200 rounded-lg p-3">
                  {/* Opción "Todos" */}
                  <label className="flex items-center space-x-2 p-2 bg-gray-50 rounded cursor-pointer hover:bg-gray-100 transition-colors">
                    <input
                      type="checkbox"
                      checked={isAllSelected()}
                      onChange={() => handleSensorSelection("todos")}
                      className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                    />
                    <div className="flex items-center space-x-2">
                      <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                      <span className="text-sm font-medium text-gray-900">
                        Todos los sensores ({sensors.length})
                      </span>
                    </div>
                  </label>

                  {/* Sensores individuales */}
                  {sensors.length > 0 ? (
                    sensors.map((sensor, index) => {
                      const sensorId = sensor.id || `sensor_${index}`;
                      return (
                        <label
                          key={sensorId}
                          className="flex items-center space-x-2 p-2 bg-gray-50 rounded cursor-pointer hover:bg-gray-100 transition-colors"
                        >
                          <input
                            type="checkbox"
                            checked={isSensorSelected(sensorId)}
                            onChange={() => handleSensorSelection(sensorId)}
                            className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                          />
                          <div className="flex items-center justify-between w-full">
                            <div className="flex items-center space-x-2">
                              <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                              <div>
                                <p className="text-sm font-medium text-gray-900">
                                  {sensor.nombre ||
                                    sensor.id ||
                                    `Sensor ${index + 1}`}
                                </p>
                                <p className="text-xs text-gray-600">
                                  {sensor.id}
                                </p>
                              </div>
                            </div>
                          </div>
                        </label>
                      );
                    })
                  ) : (
                    <div className="text-center py-4 text-gray-500">
                      <Wifi className="w-6 h-6 mx-auto mb-1 text-gray-400" />
                      <p className="text-sm">No hay sensores conectados</p>
                    </div>
                  )}
                </div>
              )}

              {/* Resumen de selección */}
              {selectedSensors.length > 0 && (
                <div className="mt-2 p-2 bg-blue-50 border border-blue-200 rounded text-xs text-blue-800">
                  <span className="font-medium">
                    {selectedSensors.length} sensor
                    {selectedSensors.length !== 1 ? "es" : ""} seleccionado
                    {selectedSensors.length !== 1 ? "s" : ""}:
                  </span>{" "}
                  {selectedSensors.join(", ")}
                </div>
              )}
            </div>
          </div>

          {/* Advanced Settings */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold text-gray-900">
              Ajustes avanzados
            </h3>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Rango de frecuencia (MHz)
              </label>
              <select
                value={config.mode}
                onChange={(e) =>
                  handleModeChange(
                    e.target.value as "SMA" | "FM" | "FM_250_KHz"
                  )
                }
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="SMA">SMA</option>
                <option value="FM">FM (500 kHz)</option>
                <option value="FM_250_KHz">FM (250 kHz)</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Centros de frecuencia seleccionados (MHz)
              </label>
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    placeholder="Centro (MHz)"
                    value={centerInput}
                    onChange={(e) => {
                      setCenterInput(e.target.value);
                      if (centerError) setCenterError(null);
                    }}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        tryAddCenter();
                      }
                    }}
                    className="w-1/2 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                  <input
                    type="number"
                    placeholder="Umbral (dBm)"
                    value={thresholdInput}
                    onChange={(e) => {
                      setThresholdInput(e.target.value);
                      if (centerError) setCenterError(null);
                    }}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        tryAddCenter();
                      }
                    }}
                    className="w-1/3 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                  <button
                    type="button"
                    onClick={tryAddCenter}
                    className="px-3 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
                  >
                    Agregar
                  </button>
                </div>
                {centerError && (
                  <p className="text-sm text-red-600">{centerError}</p>
                )}
                <div className="flex flex-wrap items-center gap-2">
                  {config.selectedCenters.length > 0 ? (
                    config.selectedCenters.map(([frequency, threshold]) => (
                      <span
                        key={frequency}
                        className="inline-flex items-center gap-2 px-2 py-1 bg-blue-100 text-blue-800 text-sm rounded-md"
                      >
                        <span>{frequency}</span>
                        <span className="text-xs text-blue-700">
                          ({threshold} dBm)
                        </span>
                        <button
                          type="button"
                          onClick={() => handleRemoveCenter(frequency)}
                          className="hover:bg-blue-200 rounded-full p-0.5"
                        >
                          <X className="w-3 h-3" />
                        </button>
                      </span>
                    ))
                  ) : (
                    <span className="text-gray-500 text-sm">
                      Ingrese centros y umbrales de piso de ruido, luego
                      presione Agregar.
                    </span>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Status Messages */}
        {(sendStatus || startStatus) && (
          <div
            className={`mt-6 p-4 rounded-lg flex items-center space-x-3 ${
              sendStatus === "success" || startStatus === "success"
                ? "bg-green-50 border border-green-200"
                : sendStatus === "error" || startStatus === "error"
                ? "bg-red-50 border border-red-200"
                : "bg-blue-50 border border-blue-200"
            }`}
          >
            {sendStatus === "success" || startStatus === "success" ? (
              <CheckCircle className="w-5 h-5 text-green-600" />
            ) : sendStatus === "error" || startStatus === "error" ? (
              <AlertCircle className="w-5 h-5 text-red-600" />
            ) : (
              <div className="w-5 h-5 border-2 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
            )}
            <div>
              <p
                className={`font-medium ${
                  sendStatus === "success" || startStatus === "success"
                    ? "text-green-900"
                    : sendStatus === "error" || startStatus === "error"
                    ? "text-red-900"
                    : "text-blue-900"
                }`}
              >
                {startStatus === "configuring"
                  ? "Enviando configuración..."
                  : startStatus === "starting"
                  ? "Iniciando dispositivo..."
                  : startStatus === "success"
                  ? "¡Dispositivo iniciado correctamente!"
                  : startStatus === "error"
                  ? "Error al iniciar el dispositivo"
                  : sendStatus === "success"
                  ? "¡Configuración enviada correctamente!"
                  : "Error al enviar la configuración"}
              </p>
              {lastSent &&
                (sendStatus === "success" || startStatus === "success") && (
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
              className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-colors ${
                deviceStatus === "running"
                  ? "bg-green-100 text-green-800 border border-green-200 cursor-not-allowed"
                  : "bg-green-600 text-white hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed"
              }`}
            >
              <span>
                {isStarting
                  ? startStatus === "configuring"
                    ? "Configurando..."
                    : startStatus === "starting"
                    ? "Iniciando..."
                    : "Empezando..."
                  : "Empezar"}
              </span>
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
              className="flex items-center space-x-2 px-4 py-2 border border-blue-300 text-blue-600 rounded-lg hover:bg-blue-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <Send className="w-4 h-4" />
              <span>{isSending ? "Enviando..." : "Solo enviar config"}</span>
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
