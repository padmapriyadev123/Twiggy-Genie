import { useEffect, useState } from 'react';

interface FoodImageProps {
  src: string;
  alt: string;
  className?: string;
  fallbackSrc?: string;
  eager?: boolean;
}

export function FoodImage({
  src,
  alt,
  className = '',
  fallbackSrc = '/images/fallback-food.svg',
  eager = false,
}: FoodImageProps) {
  const normalizedSrc = src?.trim() ? src.trim() : fallbackSrc;
  const [loaded, setLoaded] = useState(false);
  const [currentSrc, setCurrentSrc] = useState(normalizedSrc);

  useEffect(() => {
    setLoaded(false);
    setCurrentSrc(normalizedSrc);
  }, [normalizedSrc]);

  return (
    <div className="relative h-full w-full overflow-hidden bg-parchment">
      {!loaded && (
        <div
          aria-hidden="true"
          className="absolute inset-0 animate-pulse bg-gradient-to-br from-parchment via-cream to-parchment"
        />
      )}
      <img
        src={currentSrc}
        alt={alt}
        loading={eager ? 'eager' : 'lazy'}
        decoding="async"
        referrerPolicy="no-referrer"
        onLoad={() => setLoaded(true)}
        onError={() => {
          if (currentSrc !== fallbackSrc) {
            setLoaded(false);
            setCurrentSrc(fallbackSrc);
          } else {
            setLoaded(true);
          }
        }}
        className={`h-full w-full object-cover transition-opacity duration-300 ${
          loaded ? 'opacity-100' : 'opacity-0'
        } ${className}`}
      />
    </div>
  );
}
