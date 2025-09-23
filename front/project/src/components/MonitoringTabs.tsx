import React, { useState } from "react";
import { Activity, History, AlertTriangle } from "lucide-react";
import { WebSocketTab } from "./WebSocketTab";
import { HistoryTab } from "./HistoryTab";

export type MonitoringTab = "websocket" | "normal" | "anomaly";

export const MonitoringTabs: React.FC = () => {
  const [activeTab, setActiveTab] = useState<MonitoringTab>("websocket");

  const tabs = [
    {
      id: "websocket" as MonitoringTab,
      label: "Datos en vivo",
      icon: Activity,
      color: "text-blue-600",
      activeColor: "border-blue-600 text-blue-600",
    },
    {
      id: "normal" as MonitoringTab,
      label: "Historial normal",
      icon: History,
      color: "text-green-600",
      activeColor: "border-green-600 text-green-600",
    },
    {
      id: "anomaly" as MonitoringTab,
      label: "Historial de anomalías",
      icon: AlertTriangle,
      color: "text-red-600",
      activeColor: "border-red-600 text-red-600",
    },
  ];

  const renderTabContent = () => {
    switch (activeTab) {
      case "websocket":
        return <WebSocketTab />;
      case "normal":
        return <HistoryTab type="normal" />;
      case "anomaly":
        return <HistoryTab type="anomaly" />;
      default:
        return <WebSocketTab />;
    }
  };

  return (
    <div className="space-y-6">
      {/* Tab Navigation */}
      <div className="border-b border-gray-200">
        <nav className="-mb-px flex space-x-8">
          {tabs.map((tab) => {
            const TabIcon = tab.icon;
            const isActive = activeTab === tab.id;

            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center space-x-2 py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                  isActive
                    ? `${tab.activeColor} border-b-2`
                    : "border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300"
                }`}
              >
                <TabIcon className="w-5 h-5" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Tab Content */}
      <div>{renderTabContent()}</div>
    </div>
  );
};
