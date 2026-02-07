/**
 * Job-related types.
 */

export type JobStatus =
    | 'pending'
    | 'analyzing'
    | 'ready_for_edit'
    | 'generating'
    | 'rendering'
    | 'completed'
    | 'failed';

export interface JobProgress {
    job_id: string;
    status: JobStatus;
    progress: number;
    current_stage: string | null;
    error: string | null;
    created_at: string;
    updated_at: string;
}

export interface JobResult {
    job_id: string;
    status: JobStatus;
    device_spec: import('./device-spec').DeviceSpec | null;
    outputs: {
        glb?: string;
        usdz?: string;
        turntable_mp4?: string;
        stills?: string[];
    };
    created_at: string;
    completed_at: string | null;
}
