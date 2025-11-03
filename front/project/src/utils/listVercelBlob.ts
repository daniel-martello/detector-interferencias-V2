/**
 * Utilidades para listar archivos desde Vercel Blob Storage
 * A través del backend para evitar problemas de CORS
 */

export interface BlobFile {
  pathname: string;
  size: number;
  uploadedAt: string;
  url: string;
}

export interface ListBlobResult {
  blobs: BlobFile[];
  cursor?: string;
  hasMore: boolean;
}

/**
 * Lista archivos de Vercel Blob Storage con paginado
 * Usa el endpoint del backend para evitar problemas de CORS
 * 
 * @param prefix Prefijo para filtrar archivos (ej: "Anomalia/", "Normal/")
 * @param limit Cantidad de archivos a retornar
 * @param cursor Cursor para paginación
 * @returns Lista de archivos con información de paginación
 */
export async function listVercelBlobFiles(
  prefix: string,
  limit: number = 100,
  cursor?: string
): Promise<ListBlobResult> {
  try {
    const params = new URLSearchParams({
      prefix,
      limit: limit.toString(),
    });
    
    if (cursor) {
      params.append('cursor', cursor);
    }

    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    const response = await fetch(
      `${apiUrl}/api/vercel-blob/list?${params.toString()}`
    );

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Error listando archivos: ${response.status} - ${errorText}`);
    }

    const data = await response.json();
    
    return {
      blobs: data.blobs || [],
      cursor: data.cursor || undefined,
      hasMore: data.hasMore || false,
    };
  } catch (error) {
    console.error('Error listando archivos de Vercel Blob:', error);
    throw error;
  }
}

/**
 * Convierte un archivo de Vercel Blob a un DataItem
 */
export function blobToDataItem(blob: BlobFile, type: 'normal' | 'anomaly'): {
  id: string;
  timestamp: Date;
  type: 'normal' | 'anomaly';
  metadata: {
    sensor: string;
    center: number;
    pressure: number;
    location: string;
    confidence: number;
  };
  imageUrl: string;
  description: string;
} {
  // Extraer información del pathname: tipo/fecha/nombre_archivo
  const pathParts = blob.pathname.split('/');
  const fileName = pathParts[pathParts.length - 1];
  const dateStr = pathParts.length > 1 ? pathParts[pathParts.length - 2] : '';
  
  // Intentar extraer timestamp del nombre del archivo
  // Formato esperado: YYYYMMDDTHHMMSSZ_nombre.png
  const timestampMatch = fileName.match(/(\d{8}T\d{6}Z)/);
  const timestamp = timestampMatch 
    ? parseTimestamp(timestampMatch[1])
    : new Date(blob.uploadedAt);

  // Extraer banda y ancho de banda del nombre del archivo
  // Formatos esperados: FM_250_KHz_..., SMA_...; preferir "FM 250 KHz"
  let sensor = 'Unknown';
  const sensorRichMatch = fileName.match(/^(FM|SMA)[_\s]?(\d+)[_\s]?KHz/i);
  if (sensorRichMatch) {
    const band = sensorRichMatch[1].toUpperCase();
    const bw = sensorRichMatch[2];
    sensor = `${band} ${bw} KHz`;
  } else {
    const sensorSimpleMatch = fileName.match(/(FM|SMA)[_\s]?(\d+)/i);
    if (sensorSimpleMatch) {
      sensor = `${sensorSimpleMatch[1].toUpperCase()} ${sensorSimpleMatch[2]}`;
    } else {
      const bandOnly = fileName.match(/(FM|SMA)/i);
      sensor = bandOnly ? bandOnly[0].toUpperCase() : 'Unknown';
    }
  }

  // Extraer center del nombre del archivo
  // Formato: FM_250_KHz_sweep_102.3_20251102_195337.png
  // El centro es el número que viene después de "sweep_"
  const centerMatch = fileName.match(/sweep[_-](\d+\.?\d*)/i);
  const center = centerMatch ? parseFloat(centerMatch[1]) : 0;

  return {
    id: blob.pathname.replace(/\//g, '_'),
    timestamp,
    type,
    metadata: {
      sensor,
      center,
      pressure: 0,
      location: dateStr || 'Unknown',
      confidence: 85, // Valor por defecto
    },
    imageUrl: blob.url,
    description: `Archivo: ${fileName}`,
  };
}

/**
 * Parsea un timestamp del formato YYYYMMDDTHHMMSSZ
 */
function parseTimestamp(timestamp: string): Date {
  // Formato: 20250115T143022Z
  const year = parseInt(timestamp.substring(0, 4));
  const month = parseInt(timestamp.substring(4, 6)) - 1; // Meses son 0-indexed
  const day = parseInt(timestamp.substring(6, 8));
  const hour = parseInt(timestamp.substring(9, 11));
  const minute = parseInt(timestamp.substring(11, 13));
  const second = parseInt(timestamp.substring(13, 15));
  
  return new Date(Date.UTC(year, month, day, hour, minute, second));
}

/**
 * Lista todos los archivos de un tipo con paginado usando cursor
 */
export async function listBlobFilesPaginated(
  tipo: 'Anomalia' | 'Normal' | 'Piso de ruido',
  cursor?: string,
  pageSize: number = 20
): Promise<{
  items: ReturnType<typeof blobToDataItem>[];
  cursor?: string;
  hasMore: boolean;
}> {
  const prefix = `${tipo}/`;
  
  try {
    const result = await listVercelBlobFiles(prefix, pageSize, cursor);
    
    // Convertir a DataItems
    const dataType: 'normal' | 'anomaly' = tipo === 'Anomalia' ? 'anomaly' : 'normal';
    const items = result.blobs
      .map(blob => blobToDataItem(blob, dataType))
      .sort((a, b) => b.timestamp.getTime() - a.timestamp.getTime()); // Más recientes primero
    
    return {
      items,
      cursor: result.cursor,
      hasMore: result.hasMore,
    };
  } catch (error) {
    console.error('Error listando archivos:', error);
    return {
      items: [],
      hasMore: false,
    };
  }
}
