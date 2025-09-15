import React, { useState } from 'react';
import { Send, Save, RotateCcw, CheckCircle, AlertCircle, Wifi } from 'lucide-react';

interface DeviceConfig {
  sensorId: string;
  interval: number;
  referenceLevel: number;
  location: string;
  enableAnomalyDetection: boolean;
  mode: 'sma' | 'fm';
  dataFormat: 'json' | 'xml';
  compressionEnabled: boolean;
}

export const ConfigurationTab: React.FC = () => {
  const [config, setConfig] = useState<DeviceConfig>({
    sensorId: 'SENSOR_001',
    interval: 30,
    referenceLevel: -30,
    location: 'Building A - Floor 1',
    enableAnomalyDetection: true,
    mode: 'sma',
    dataFormat: 'json',
    compressionEnabled: true
  });

  const [isSending, setIsSending] = useState(false);
  const [lastSent, setLastSent] = useState<Date | null>(null);
  const [sendStatus, setSendStatus] = useState<'success' | 'error' | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const [isStopping, setIsStopping] = useState(false);
  const [deviceStatus, setDeviceStatus] = useState<'running' | 'stopped' | null>(null);

  const handleConfigChange = (key: keyof DeviceConfig, value: any) => {
    setConfig(prev => ({
      ...prev,
      [key]: value
    }));
  };

  const handleSendConfig = async () => {
    setIsSending(true);
    setSendStatus(null);

    const payload = {
    ...config,
    referenceLevel: config.referenceLevel > 0 ? -config.referenceLevel : config.referenceLevel
  };

    try {
      // Simulate API call to send configuration
      const response = await fetch('https://tesis-enacom.onrender.com/device/config', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload)
      });

      if (response.ok) {
        setSendStatus('success');
        setLastSent(new Date());
      } else {
        throw new Error('Failed to send configuration');
      }
    } catch (error) {
      console.error('Error sending configuration:', error);
      setSendStatus('error');
    }

    setIsSending(false);
  };

  const handleStart = async () => {
    setIsStarting(true);

    try {
      const response = await fetch('https://tesis-enacom.onrender.com/device/start', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        }
      });

      if (response.ok) {
        setDeviceStatus('running');
      } else {
        throw new Error('Failed to start device');
      }
    } catch (error) {
      console.error('Error starting device:', error);
    }

    setIsStarting(false);
  };

  const handleStop = async () => {
    setIsStopping(true);

    try {
      const response = await fetch('https://tesis-enacom.onrender.com/device/stop', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        }
      });

      if (response.ok) {
        setDeviceStatus('stopped');
      } else {
        throw new Error('Failed to stop device');
      }
    } catch (error) {
      console.error('Error stopping device:', error);
    }

    setIsStopping(false);
  };

  const handleReset = () => {
    setConfig({
      sensorId: 'SENSOR_001',
      interval: 30,
      referenceLevel: -30,
      location: 'Building A - Floor 1',
      enableAnomalyDetection: true,
      mode: 'sma',
      dataFormat: 'json',
      compressionEnabled: true
    });
    setSendStatus(null);
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Device Configuration</h2>
        <p className="text-gray-600">Configure sensor parameters and data collection settings</p>
      </div>

      {/* Status Banner */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <div className="flex items-center space-x-3">
          <Wifi className="w-5 h-5 text-blue-600" />
          <div>
            <h3 className="font-medium text-blue-900">Device Connection Status</h3>
            <p className="text-sm text-blue-700">Connected to device. Ready to receive configuration.</p>
          </div>
        </div>
      </div>

      {/* Configuration Form */}
      <div className="bg-white rounded-lg border border-gray-200 p-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Basic Settings */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold text-gray-900">Basic Settings</h3>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Sensor ID
              </label>
              <input
                type="text"
                value={config.sensorId}
                onChange={(e) => handleConfigChange('sensorId', e.target.value)}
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
                onChange={(e) => handleConfigChange('interval', parseInt(e.target.value))}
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
                onChange={(e) => handleConfigChange('referenceLevel', parseFloat(e.target.value))}
                min="-150"
                max="0"
                step="0.1"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Location
              </label>
              <input
                type="text"
                value={config.location}
                onChange={(e) => handleConfigChange('location', e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          </div>

          {/* Advanced Settings */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold text-gray-900">Advanced Settings</h3>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Rango de frecuencia
              </label>
              <select
                value={config.mode}
                onChange={(e) => handleConfigChange('mode', e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="FM">FM</option>
                <option value="SMA">SMA</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Data Format
              </label>
              <select
                value={config.dataFormat}
                onChange={(e) => handleConfigChange('dataFormat', e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="json">JSON</option>
                <option value="xml">XML</option>
              </select>
            </div>

            <div className="space-y-3">
              <div className="flex items-center">
                <input
                  type="checkbox"
                  id="anomalyDetection"
                  checked={config.enableAnomalyDetection}
                  onChange={(e) => handleConfigChange('enableAnomalyDetection', e.target.checked)}
                  className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                />
                <label htmlFor="anomalyDetection" className="ml-2 text-sm text-gray-700">
                  Enable Anomaly Detection
                </label>
              </div>

              <div className="flex items-center">
                <input
                  type="checkbox"
                  id="compression"
                  checked={config.compressionEnabled}
                  onChange={(e) => handleConfigChange('compressionEnabled', e.target.checked)}
                  className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                />
                <label htmlFor="compression" className="ml-2 text-sm text-gray-700">
                  Enable Data Compression
                </label>
              </div>
            </div>
          </div>
        </div>

        {/* Status Messages */}
        {sendStatus && (
          <div className={`mt-6 p-4 rounded-lg flex items-center space-x-3 ${
            sendStatus === 'success' 
              ? 'bg-green-50 border border-green-200' 
              : 'bg-red-50 border border-red-200'
          }`}>
            {sendStatus === 'success' ? (
              <CheckCircle className="w-5 h-5 text-green-600" />
            ) : (
              <AlertCircle className="w-5 h-5 text-red-600" />
            )}
            <div>
              <p className={`font-medium ${
                sendStatus === 'success' ? 'text-green-900' : 'text-red-900'
              }`}>
                {sendStatus === 'success'
                  ? 'Configuration sent successfully!'
                  : 'Failed to send configuration'}
              </p>
              {lastSent && sendStatus === 'success' && (
                <p className="text-sm text-green-700">
                  Last sent: {lastSent.toLocaleString()}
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
              disabled={isStarting || deviceStatus === 'running'}
              className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-colors ${
                deviceStatus === 'running'
                  ? 'bg-green-100 text-green-800 border border-green-200 cursor-not-allowed'
                  : 'bg-green-600 text-white hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed'
              }`}
            >
              <span>{isStarting ? 'Starting...' : 'Start Device'}</span>
            </button>

            <button
              onClick={handleStop}
              disabled={isStopping || deviceStatus === 'stopped'}
              className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-colors ${
                deviceStatus === 'stopped'
                  ? 'bg-gray-100 text-gray-800 border border-gray-200 cursor-not-allowed'
                  : 'bg-red-600 text-white hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed'
              }`}
            >
              <span>{isStopping ? 'Stopping...' : 'Stop Device'}</span>
            </button>

            {deviceStatus && (
              <div className={`px-3 py-1 rounded-full text-sm font-medium ${
                deviceStatus === 'running'
                  ? 'bg-green-100 text-green-800'
                  : 'bg-gray-100 text-gray-800'
              }`}>
                Device {deviceStatus}
              </div>
            )}
          </div>

          <div className="flex space-x-3">
            <button
              onClick={handleReset}
              className="flex items-center space-x-2 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
            >
              <RotateCcw className="w-4 h-4" />
              <span>Reset</span>
            </button>

            <button
              onClick={handleSendConfig}
              disabled={isSending}
              className="flex items-center space-x-2 px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <Send className="w-4 h-4" />
              <span>{isSending ? 'Sending...' : 'Send Configuration'}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Configuration Preview */}
      <div className="bg-gray-50 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Configuration Preview</h3>
        <pre className="bg-white p-4 rounded-lg border text-sm overflow-x-auto">
          {JSON.stringify(config, null, 2)}
        </pre>
      </div>
    </div>
  );
};