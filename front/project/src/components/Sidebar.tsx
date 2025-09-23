import React from "react";
import { Activity, Settings, ChevronLeft, ChevronRight } from "lucide-react";

export type SidebarSection = "monitoring" | "configuration";

interface SidebarProps {
  activeSection: SidebarSection;
  isCollapsed: boolean;
  onSectionChange: (section: SidebarSection) => void;
  onToggleCollapse: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeSection,
  isCollapsed,
  onSectionChange,
  onToggleCollapse,
}) => {
  const sections = [
    {
      id: "monitoring" as SidebarSection,
      label: "Monitoreo de datos",
      icon: Activity,
    },
    {
      id: "configuration" as SidebarSection,
      label: "Configuración Dispositivo",
      icon: Settings,
    },
  ];

  return (
    <div
      className={`bg-white border-r border-gray-200 transition-all duration-300 ${
        isCollapsed ? "w-16" : "w-64"
      }`}
    >
      <div className="flex flex-col h-full">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-gray-200">
          {!isCollapsed && (
            <div className="flex items-center space-x-3">
              <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
                <Activity className="w-5 h-5 text-white" />
              </div>
              <div>
                <h1 className="text-lg font-bold text-gray-900">
                  Monitor de sensores
                </h1>
                <p className="text-xs text-gray-500">Gestión de dispositivos</p>
              </div>
            </div>
          )}

          <button
            onClick={onToggleCollapse}
            className="p-1.5 rounded-lg hover:bg-gray-100 transition-colors"
          >
            {isCollapsed ? (
              <ChevronRight className="w-4 h-4 text-gray-600" />
            ) : (
              <ChevronLeft className="w-4 h-4 text-gray-600" />
            )}
          </button>
        </div>

        {/* Navigation */}
        <div className="flex-1">
          <nav className="p-2 space-y-1">
            {sections.map((section) => {
              const SectionIcon = section.icon;
              const isActiveSection = activeSection === section.id;

              return (
                <div key={section.id}>
                  <button
                    onClick={() => onSectionChange(section.id)}
                    className={`w-full flex items-center px-3 py-2 text-sm font-medium rounded-lg transition-colors ${
                      isActiveSection
                        ? "bg-blue-50 text-blue-700"
                        : "text-gray-700 hover:bg-gray-50"
                    }`}
                    title={isCollapsed ? section.label : undefined}
                  >
                    <SectionIcon className="w-5 h-5 flex-shrink-0" />
                    {!isCollapsed && (
                      <span className="ml-3">{section.label}</span>
                    )}
                  </button>
                </div>
              );
            })}
          </nav>
        </div>

        {/* Footer */}
        {!isCollapsed && (
          <div className="p-4 border-t border-gray-200">
            <div className="text-xs text-gray-500">
              <p>Estado del dispositivo: Conectado</p>
              <p>Última actualización: {new Date().toLocaleTimeString()}</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
