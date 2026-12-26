import { useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';

export default function LoadingSpinner() {
  const [isSlow, setIsSlow] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => {
      setIsSlow(true);
    }, 3500);
    return () => clearTimeout(timer);
  }, []);

  return (
    <div className="flex flex-col items-center justify-center p-10 card animate-pulse bg-white border border-slate-100 shadow-sm">
      <RefreshCw className="w-10 h-10 text-primary animate-spin mb-4" />
      <span className="text-sm font-semibold text-text">Analyzing leaf imagery...</span>
      <p className="text-xs text-text-secondary mt-1 text-center max-w-[260px]">
        Running neural network inference with ONNX Runtime
      </p>
      {isSlow && (
        <div className="mt-4 p-2.5 bg-amber-50 border border-amber-200 rounded-lg text-amber-800 text-xs text-center max-w-xs animate-fade-in">
          Connecting to cloud service. If the server was idle, it may take a few seconds to wake up.
        </div>
      )}
    </div>
  );
}
