export type AnyFunction = (...args: any[]) => any;
export type FlowmarkLevel = 'core' | 'support' | 'detail' | 'utility' | 'external';
export type FlowmarkMetadata = {
    level?: FlowmarkLevel;
    tags?: string[];
};
export declare function flow<TTarget extends AnyFunction>(_label: string, target: TTarget, _metadata?: FlowmarkMetadata): TTarget;
export declare function step<TTarget extends AnyFunction>(_label: string, target: TTarget, _metadata?: FlowmarkMetadata): TTarget;
export declare function branch(_label: string, condition: unknown, _metadata?: FlowmarkMetadata): boolean;
export declare function loop<T>(_label: string, iterable: T, _metadata?: FlowmarkMetadata): T;
//# sourceMappingURL=index.d.ts.map