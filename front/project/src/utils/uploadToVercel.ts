import { put } from '@vercel/blob';

/**
 * Sube una imagen a Vercel Blob Storage desde una URL
 * 
 * @param imageUrl URL de la imagen a descargar y subir
 * @param prediction Tipo de predicción: "Anomalia", "Normal", o "Piso de ruido"
 * @returns URL del archivo subido en Vercel Blob
 */
export async function uploadImageToVercel(
  imageUrl: string,
  prediction: string
): Promise<string | null> {
  // Vite solo expone variables con prefijo VITE_, así que aunque el token
  // se llame SWEEPS_READ_WRITE_TOKEN en Vercel, en el frontend debe estar
  // como VITE_SWEEPS_READ_WRITE_TOKEN
  const blobToken = import.meta.env.VITE_SWEEPS_READ_WRITE_TOKEN;

  if (!blobToken) {
    console.warn('⚠️ Vercel Blob no configurado: falta VITE_SWEEPS_READ_WRITE_TOKEN');
    console.warn('💡 Nota: En Vercel, la variable debe llamarse VITE_SWEEPS_READ_WRITE_TOKEN (con prefijo VITE_)');
    return null;
  }

  try {
    // Descargar la imagen desde la URL
    const response = await fetch(imageUrl);
    if (!response.ok) {
      throw new Error(`Error descargando imagen: ${response.statusText}`);
    }

    const blob = await response.blob();
    
    // Normalizar el tipo de predicción para la estructura de carpetas
    const tipo = normalizePrediction(prediction);
    
    // Generar nombre del archivo con fecha
    const fecha = new Date().toISOString().split('T')[0]; // YYYY-MM-DD
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const fileName = imageUrl.split('/').pop() || `image-${timestamp}.png`;
    const blobPath = `${tipo}/${fecha}/${fileName}`;

    console.log(`📤 Subiendo imagen a Vercel Blob: ${blobPath}...`);

    // Subir a Vercel Blob usando put() directamente
    const result = await put(blobPath, blob, {
      access: 'public',
      token: blobToken,
    });

    console.log(`✅ Imagen subida exitosamente: ${result.url}`);
    return result.url;
  } catch (error) {
    console.error('❌ Error subiendo  imagen a Vercel Blob:', error);
    return null;
  }
}

/**
 * Normaliza el tipo de predicción para la estructura de carpetas
 */
function normalizePrediction(prediction: string): string {
  const predLower = prediction.toLowerCase();
  if (predLower.includes('anomalia') || predLower.includes('anomaly')) {
    return 'Anomalia';
  }
  if (predLower.includes('piso') || predLower.includes('ruido')) {
    return 'Piso de ruido';
  }
  return 'Normal';
}

