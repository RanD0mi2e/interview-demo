package com.pzj.assets_management.shared.persistence;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.baomidou.mybatisplus.extension.plugins.inner.TenantLineInnerInterceptor;
import com.pzj.assets_management.shared.tenant.TenantContext;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

/** 不需要数据库：直接验证租户拦截器对 SQL 的改写。 */
class MybatisPlusConfigTests {

    private final TenantLineInnerInterceptor tenant =
            new TenantLineInnerInterceptor(new MybatisPlusConfig.TenantHandler());

    @AfterEach
    void clear() {
        TenantContext.clear();
    }

    @Test
    void addsTenantConditionToSelect() {
        TenantContext.set(7);
        assertThat(tenant.parserSingle("SELECT id FROM asset WHERE status = ?", null))
                .isEqualTo("SELECT id FROM asset WHERE status = ? AND tenant_id = 7");
    }

    @Test
    void addsTenantColumnToInsert() {
        TenantContext.set(7);
        assertThat(tenant.parserSingle("INSERT INTO asset (name) VALUES (?)", null))
                .isEqualTo("INSERT INTO asset (name, tenant_id) VALUES (?, 7)");
    }

    @Test
    void skipsGlobalTables() {
        TenantContext.set(7);
        assertThat(tenant.parserSingle("SELECT id FROM tenant", null)).isEqualTo("SELECT id FROM tenant");
    }

    @Test
    void failsWithoutSingleTenant() {
        assertThatThrownBy(() -> tenant.parserSingle("SELECT id FROM asset", null))
                .hasStackTraceContaining("没有唯一的租户上下文");
        TenantContext.set(1, 2);
        assertThatThrownBy(() -> tenant.parserSingle("SELECT id FROM asset", null))
                .hasStackTraceContaining("没有唯一的租户上下文");
    }
}
