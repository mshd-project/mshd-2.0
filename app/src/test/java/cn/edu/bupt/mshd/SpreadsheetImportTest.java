package cn.edu.bupt.mshd;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.charset.StandardCharsets;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.mock.web.MockMultipartFile;

class SpreadsheetImportTest {
    private static final String CODE = "632626200206202105220204001010302001";
    private final SpreadsheetImport importer = new SpreadsheetImport(new ObjectMapper());

    @ParameterizedTest
    @ValueSource(strings = {
            "\uFEFF\"business_code\",\"description\",\"observed_at\"\r\n\"" + CODE + "\",\"520平方米\",\"\"",
            "\"business_code\",\"description\"\r\n\"" + CODE + "\",\"520平方米\"",
            "\uFEFFid,description\n" + CODE + ",520平方米",
            "id,description\n" + CODE + ",520平方米"})
    void readsCsvWithOrWithoutBomAndQuotes(String csv) {
        var items = importer.read(file(csv));
        assertEquals(1, items.size());
        assertEquals(CODE, items.get(0).path("business_code").asText());
        assertEquals("520平方米", items.get(0).path("description").asText());
        assertEquals(2, items.get(0).path("line_no").asInt());
    }

    @Test
    void stillRejectsMissingHeadersAndEmptyContent() {
        assertThrows(ApiProblem.class, () -> importer.read(file("\uFEFF\"foo\",\"description\"\r\n\"1\",\"2\"")));
        assertThrows(ApiProblem.class, () -> importer.read(file("\uFEFF")));
    }

    private static MockMultipartFile file(String csv) {
        return new MockMultipartFile("file", "text.csv", "text/csv", csv.getBytes(StandardCharsets.UTF_8));
    }
}
